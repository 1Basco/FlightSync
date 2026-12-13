"""Geometry for 60 fps Resolve timelines. Coordinates use frame height units."""

SIZES = {"1:1": (1080,1080), "9:16": (1080,1920), "16:9": (1920,1080),
         "4:5": (1080,1350), "4:3": (1440,1080)}
MODES = {"PiP": "PiP", "Empilhado": "Stack", "Lado a lado": "Lado_a_Lado",
         "Só sincronizar": "Sync"}


def geometry(mode, ratio, lane, video):
    width, height = SIZES[ratio]
    aspect = video["width"]/video["height"]
    fitted = min(width, height*aspect)
    x = y = 0
    if mode == "PiP":
        if lane == 1:
            size = max(width, height*aspect)
        else:
            size = min(width*.36, height*.32*aspect)
            margin = .035*min(width,height)
            x = (width-size)/2-margin
            y = -(height-size/aspect)/2+margin
    elif mode == "Empilhado":
        size = min(width,height*aspect/2)
        y = (1 if lane == 1 else -1)*size/aspect/2
    elif mode == "Lado a lado":
        size = min(width/2,height*aspect)
        x = (-1 if lane == 1 else 1)*size/2
    else:
        return None
    return x*100/height,y*100/height,size/fitted
