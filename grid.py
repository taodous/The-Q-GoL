import numpy as np

class Grid : 
    def __init__(self,width,height):
        self.width = width
        self.height = height
        self.cells = np.zeros((height,width),dtype=np.uint8)

    def step(self):
        # Bords morts : on entoure la grille d'une couronne de cellules mortes
        padded = np.pad(self.cells, 1, mode="constant", constant_values=0)

        # Nombre de voisins vivants pour chaque cellule (somme des 8 décalages)
        h, w = self.height, self.width
        neighbors = (
            padded[0:h,     0:w]   + padded[0:h,     1:w+1]   + padded[0:h,     2:w+2] +
            padded[1:h+1,   0:w]                              + padded[1:h+1,   2:w+2] +
            padded[2:h+2,   0:w]   + padded[2:h+2,   1:w+1]   + padded[2:h+2,   2:w+2]
        )

        alive = self.cells == 1
        # Une cellule vivante survit avec 2 ou 3 voisins,
        # une cellule morte naît avec exactement 3 voisins
        survive = alive & ((neighbors == 2) | (neighbors == 3))
        birth = ~alive & (neighbors == 3)

        self.cells = (survive | birth).astype(np.uint8)

    def resize(self, new_width, new_height):
        # Nouvelle grille vide, l'ancienne est recopiée au centre :
        # si elle grandit, on ajoute des cellules mortes autour,
        # si elle rétrécit, on coupe les bords.
        new_cells = np.zeros((new_height, new_width), dtype=np.uint8)

        def overlap(old, new):
            # Renvoie (début dans l'ancienne, début dans la nouvelle, longueur)
            offset = (new - old) // 2
            if offset >= 0:
                return 0, offset, old
            return -offset, 0, new

        ox, nx, lx = overlap(self.width, new_width)
        oy, ny, ly = overlap(self.height, new_height)
        new_cells[ny:ny+ly, nx:nx+lx] = self.cells[oy:oy+ly, ox:ox+lx]

        self.width = new_width
        self.height = new_height
        self.cells = new_cells

    def set_cell(self,x,y,alive):
        self.cells[y,x] = alive

    def clear(self):
        self.cells[:] = 0

    def randomize(self, density):
        self.cells = (np.random.rand(self.height, self.width) < density).astype(np.uint8)

