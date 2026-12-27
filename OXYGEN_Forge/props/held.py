"""2.5D props drawn in a character's hand."""
def draw_prop(c, name, at):
    x, y = at
    L = "#24105C"
    if name == "cup":
        c.poly([(x - 24, y - 44), (x + 24, y - 44), (x + 17, y + 16), (x - 17, y + 16)], "#FFFFFF", L)
        c.poly([(x - 21, y - 22), (x + 21, y - 22), (x + 19, y - 2), (x - 19, y - 2)], "#C98A52", L)
        c.stroke([(x - 27, y - 46), (x + 27, y - 46)], 9, L)
    elif name == "phone":
        c.poly([(x - 16, y - 50), (x + 16, y - 50), (x + 16, y + 8), (x - 16, y + 8)], "#1C1830", L)
        c.poly([(x - 11, y - 43), (x + 11, y - 43), (x + 11, y - 2), (x - 11, y - 2)], "#8FE3FF", L)
