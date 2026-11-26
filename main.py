import sys

import numpy as np
import pygame as pg

from grid import Grid

# Paramètres
# Le zoom est défini en "nombre de rangées visibles" plutôt qu'en pixels,
# pour que le jeu ait le même aspect quelle que soit la résolution de l'écran.
MAX_ROWS_ZOOM_IN = 15      # zoom max : ~15 rangées sur la hauteur de l'écran
MIN_CELL_SIZE = 2          # zoom min : cellules de 2 px
ZOOM_FACTOR = 1.25         # chaque cran de zoom multiplie la taille par ~1.25
START_ROWS = 90            # au départ : ~90 rangées sur la hauteur de l'écran
MIN_LINE_SIZE = 4          # pas de lignes en dessous de cette taille de cellule
FPS = 15                   # générations par seconde

COLOR_DEAD = (20, 20, 20)
COLOR_ALIVE = (240, 240, 240)
COLOR_LINES = (50, 50, 50)
COLOR_BG = (0, 0, 0)       # marge autour de la grille
# Table de couleurs : index 0 = morte, 1 = vivante
PALETTE = np.array([COLOR_DEAD, COLOR_ALIVE], dtype=np.uint8)


def build_cell_sizes(screen_h):
    # Tailles de cellule en progression géométrique, de MIN_CELL_SIZE
    # jusqu'à la taille qui donne MAX_ROWS_ZOOM_IN rangées à l'écran
    max_size = max(MIN_CELL_SIZE, screen_h // MAX_ROWS_ZOOM_IN)
    sizes = []
    size = float(MIN_CELL_SIZE)
    while size < max_size:
        s = round(size)
        if not sizes or s > sizes[-1]:
            sizes.append(s)
        size *= ZOOM_FACTOR
    # Dernier cran = exactement max_size. S'il est trop proche du
    # précédent (ex. 71 puis 72), on remplace au lieu d'ajouter.
    if sizes and max_size / sizes[-1] < ZOOM_FACTOR ** 0.5:
        sizes[-1] = max_size
    elif not sizes or sizes[-1] < max_size:
        sizes.append(max_size)
    return sizes


def closest_zoom(cell_sizes, target):
    # Index du niveau de zoom dont la taille est la plus proche de target
    return min(range(len(cell_sizes)), key=lambda i: abs(cell_sizes[i] - target))


def grid_size(screen, cell_size):
    # Nombre de cellules qui tiennent à l'écran pour cette taille
    w, h = screen.get_size()
    return w // cell_size, h // cell_size


def grid_offset(screen, grid, cell_size):
    # Décalage pour centrer la grille quand elle ne remplit pas
    # exactement l'écran (reste de la division)
    w, h = screen.get_size()
    return ((w - grid.width * cell_size) // 2,
            (h - grid.height * cell_size) // 2)


def draw_grid(screen, grid, cell_size):
    ox, oy = grid_offset(screen, grid, cell_size)
    # cells est (hauteur, largeur) ; pygame attend (largeur, hauteur, 3)
    rgb = PALETTE[grid.cells].transpose(1, 0, 2)
    surface = pg.surfarray.make_surface(rgb)
    surface = pg.transform.scale(surface, (grid.width * cell_size, grid.height * cell_size))
    screen.fill(COLOR_BG)
    screen.blit(surface, (ox, oy))


def draw_lines(screen, grid, cell_size):
    ox, oy = grid_offset(screen, grid, cell_size)
    width, height = grid.width * cell_size, grid.height * cell_size
    # Lignes verticales, entre chaque colonne
    for x in range(ox, ox + width, cell_size):
        pg.draw.line(screen, COLOR_LINES, (x, oy), (x, oy + height - 1))
    # Lignes horizontales, entre chaque rangée
    for y in range(oy, oy + height, cell_size):
        pg.draw.line(screen, COLOR_LINES, (ox, y), (ox + width - 1, y))


def main():
    # Sous Windows, sans ça la mise à l'échelle (125 %, 150 %...) fausse
    # la résolution : le plein écran serait flou et pas à la vraie taille.
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

    pg.init()
    # (0, 0) + FULLSCREEN = plein écran à la résolution du bureau
    screen = pg.display.set_mode((0, 0), pg.FULLSCREEN)
    pg.display.set_caption("Game of Life")
    clock = pg.time.Clock()

    screen_h = screen.get_height()
    cell_sizes = build_cell_sizes(screen_h)
    zoom = closest_zoom(cell_sizes, screen_h / START_ROWS)
    cell_size = cell_sizes[zoom]

    grid = Grid(*grid_size(screen, cell_size))
    grid.randomize(0.25)

    running = True
    paused = False
    show_lines = True

    def set_zoom(new_zoom):
        nonlocal zoom, cell_size
        zoom = max(0, min(new_zoom, len(cell_sizes) - 1))
        cell_size = cell_sizes[zoom]
        grid.resize(*grid_size(screen, cell_size))

    while running:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:    # quitter (seule sortie en plein écran)
                    running = False
                elif event.key == pg.K_SPACE:   # pause / reprise
                    paused = not paused
                elif event.key == pg.K_r:       # grille aléatoire
                    grid.randomize(0.25)
                elif event.key == pg.K_c:       # vider la grille
                    grid.clear()
                elif event.key == pg.K_g:       # afficher / masquer les lignes
                    show_lines = not show_lines
                elif event.key == pg.K_n and paused:  # une seule étape
                    grid.step()
                # Zoom : + agrandit les cellules (moins de cellules),
                # - les rétrécit (plus de cellules). event.unicode permet
                # de marcher en AZERTY comme en QWERTY.
                elif event.unicode in ("+", "=") or event.key == pg.K_KP_PLUS:
                    set_zoom(zoom + 1)
                elif event.unicode == "-" or event.key == pg.K_KP_MINUS:
                    set_zoom(zoom - 1)

        # Clic gauche = dessiner, clic droit = effacer
        buttons = pg.mouse.get_pressed()
        if buttons[0] or buttons[2]:
            ox, oy = grid_offset(screen, grid, cell_size)
            mx, my = pg.mouse.get_pos()
            x, y = (mx - ox) // cell_size, (my - oy) // cell_size
            if 0 <= x < grid.width and 0 <= y < grid.height:
                grid.set_cell(x, y, 1 if buttons[0] else 0)

        if not paused:
            grid.step()

        draw_grid(screen, grid, cell_size)
        if show_lines and cell_size >= MIN_LINE_SIZE:
            draw_lines(screen, grid, cell_size)
        pg.display.flip()
        clock.tick(FPS)

    pg.quit()


if __name__ == "__main__":
    main()
