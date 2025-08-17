import displayio
import adafruit_display_shapes.rect
import adafruit_display_text.label
import rgbmatrix
import board
import framebufferio
import terminalio
import adafruit_imageload.bmp as bmp_loader
import io

def init_display():
    displayio.release_displays()
    matrix = rgbmatrix.RGBMatrix(
        width=64, height=64, bit_depth=1,
        rgb_pins=[board.MTX_R1, board.MTX_G1, board.MTX_B1, board.MTX_R2, board.MTX_G2, board.MTX_B2],
        addr_pins=[board.MTX_ADDRA, board.MTX_ADDRB, board.MTX_ADDRC, board.MTX_ADDRD, board.MTX_ADDRE],
        clock_pin=board.MTX_CLK, latch_pin=board.MTX_LAT, output_enable_pin=board.MTX_OE)
    display = framebufferio.FramebufferDisplay(matrix, auto_refresh=True)
    main_group = displayio.Group()
    display.root_group = None
    return matrix, display, main_group

def display_image(image_bytes, main_group, display, logger):
    while main_group:
        main_group.pop()

    image_stream = io.BytesIO(image_bytes)

    bitmap, palette = bmp_loader.load(
        image_stream,
        bitmap=displayio.Bitmap,
        palette=displayio.Palette
    )

    image_tilegrid = displayio.TileGrid(bitmap, pixel_shader=palette)
    main_group.append(image_tilegrid)

    display.root_group = main_group