"""Görsel önizlemelerini Pillow ile Tk ``PhotoImage`` nesnesine çevirir."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageTk

DEFAULT_SIZE = (140, 140)

_PLACEHOLDER_BG = "#424242"
_PLACEHOLDER_FG = "#c8c8c8"


def _placeholder(size: tuple[int, int]) -> Image.Image:
    """Decode edilemeyen görseller için küçük bir yer tutucu çizer."""
    width, height = size
    image = Image.new("RGB", size, _PLACEHOLDER_BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle(
        (width * 0.12, height * 0.18, width * 0.88, height * 0.82),
        outline=_PLACEHOLDER_FG,
        width=2,
    )
    draw.line(
        (
            width * 0.12, height * 0.82,
            width * 0.42, height * 0.48,
            width * 0.62, height * 0.66,
            width * 0.88, height * 0.36,
        ),
        fill=_PLACEHOLDER_FG,
        width=2,
    )
    return image


def load_thumbnail(
    path: Path, size: tuple[int, int] = DEFAULT_SIZE, master: object | None = None
) -> ImageTk.PhotoImage:
    """Görseli ``size`` içine sığdırır; okunamazsa yer tutucu döndürür.

    ``master`` verilirse görsel o Tk yorumlayıcısına bağlanır; birden fazla
    kök pencere açıkken görselin doğru pencerede görünmesini sağlar. Dönen
    ``PhotoImage`` çağıran tarafından saklanmalıdır; aksi halde Tk görseli
    çöp toplayıcı tarafından serbest bırakılır.
    """
    size = (int(size[0]), int(size[1]))
    try:
        with Image.open(Path(path)) as source:
            image = source.convert("RGB")
            image.thumbnail(size, Image.Resampling.LANCZOS)
    except Exception:
        image = _placeholder(size)
    if master is None:
        return ImageTk.PhotoImage(image)
    return ImageTk.PhotoImage(image, master=master)
