import math
import os
import random
import sys
import time
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, 5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRect or 爆弾Rect（Surfaceじゃないよ）
    戻り値：タプル（横方向判定結果、縦方向判定結果）
    画面内ならTrue, 画面外ならFalse
    """

    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  #横方向のはみ出し
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  #横方向のはみ出し
        tate = False
    return yoko, tate


#1. ゲームオーバー画面（こうかとん画像の切替と「GameOver」表示）
def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー時に黒文字で「Game Over」と
    泣いているこうかとん画像を5秒間表示する関数
    引数：画面Surface
    戻り値：なし
    """
    black_sfc = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(black_sfc, (0, 0, 0), pg.Rect(0, 0, WIDTH, HEIGHT))
    black_sfc.set_alpha(200)
    fonto = pg.font.Font(None, 80)
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect()
    txt_rct.center = WIDTH // 2, HEIGHT // 2
    black_sfc.blit(txt, txt_rct)
    kk_cry_img = pg.image.load("fig/8.png")
    kk_cry_rct1 = kk_cry_img.get_rect()
    kk_cry_rct1.center = WIDTH // 2 - 200, HEIGHT // 2
    black_sfc.blit(kk_cry_img, kk_cry_rct1)
    kk_cry_rct2 = kk_cry_img.get_rect()
    kk_cry_rct2.center = WIDTH // 2 + 200, HEIGHT // 2
    black_sfc.blit(kk_cry_img, kk_cry_rct2)
    screen.blit(black_sfc, [0, 0])
    pg.display.update()
    time.sleep(5)


#2. 時間とともに爆弾が拡大，加速する
def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    サイズの異なる爆弾Surfaceを要素としたリストと加速度リストを返す関数
    引数：なし
    戻り値：タプル（爆弾Surfaceのリスト, 加速度のリスト）
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


#3. 飛ぶ方向に従ってこうかとん画像を切り替える
def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    kk_img = pg.image.load("fig/3.png")
    kk_img_flip = pg.transform.flip(kk_img, True, False)
    kk_dict = {
        (0, 0): pg.transform.rotozoom(kk_img, 0, 0.9),  #キー押下がない場合
        (5, 0): pg.transform.rotozoom(kk_img_flip, 0, 0.9),  # 右
        (5, -5): pg.transform.rotozoom(kk_img_flip, 45, 0.9),  # 右上
        (0, -5): pg.transform.rotozoom(kk_img_flip, 90, 0.9),  # 上
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 0.9),  # 左上
        (-5, 0): pg.transform.rotozoom(kk_img, 0, 0.9),  # 左
        (-5, 5): pg.transform.rotozoom(kk_img, 45, 0.9),  # 左下
        (0, 5): pg.transform.rotozoom(kk_img_flip, -90, 0.9),  # 下
        (+5, 5): pg.transform.rotozoom(kk_img_flip, -45, 0.9),  # 右下
    }
    return kk_dict


#4. 追従型爆弾（爆弾がこうかとんに近づくように移動する）
def calc_orientation(org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    orgから見てdstがある方向を向くように正規化した方向ベクトルを返す関数
    引数1 org：爆弾Rect
    引数2 dst：こうかとんRect
    引数3 current_xy：現在の移動方向ベクトルタプル
    戻り値：正規化後方向ベクトル または 現在の移動方向ベクトル
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx ** 2 + dy ** 2)
    if norm < 300:  # 距離が300未満なら慣性として現在の方向に移動する
        return current_xy
    vx = dx / norm * math.sqrt(50)
    vy = dy / norm * math.sqrt(50)
    return vx, vy

def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    kk_imgs = get_kk_imgs()  #方向転換関数の呼び出し
    bb_imgs, bb_accs = init_bb_imgs()
    bb_rct = bb_imgs[0].get_rect()  #爆弾Rectの取得
    bb_rct.centerx = random.randint(0, WIDTH)  #爆弾の初期横座標
    bb_rct.centery = random.randint(0, HEIGHT)  #爆弾の初期縦座標
    vx, vy = +5, +5 #爆弾の速度
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return

        if kk_rct.colliderect(bb_rct):  #こうかとんと爆弾衝突
            gameover(screen)
            return  #ゲームオーバー
        screen.blit(bg_img, [0, 0]) 

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]

        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):  #横か縦のどちらかがはみ出ていたら
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])  #更新前の位置に戻す

        screen.blit(kk_img, kk_rct)
        kk_img = kk_imgs[tuple(sum_mv)]  #画像の切り替え
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))  #追従型爆弾の関数呼び出し
        avx = vx * bb_accs[min(tmr // 500, 9)]
        avy = vy * bb_accs[min(tmr // 500, 9)]
        bb_img = bb_imgs[min(tmr // 500, 9)]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height
        bb_rct.move_ip(avx, avy)

        yoko, tate = check_bound(bb_rct)
        if not yoko:
            vx *= -1
        if not tate:
            vy *= -1
        screen.blit(bb_img, bb_rct)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
