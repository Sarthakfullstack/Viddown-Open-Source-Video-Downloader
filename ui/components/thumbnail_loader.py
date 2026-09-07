import io
import threading
from typing import Callable, Optional, Dict, Tuple
import requests
from PIL import Image, ImageDraw
import customtkinter as ctk

_IMAGE_CACHE: Dict[str, ctk.CTkImage] = {}

def create_placeholder_image(width: int = 240, height: int = 135) -> ctk.CTkImage:
    """Creates a sleek fallback placeholder CTkImage."""
    img = Image.new("RGBA", (width, height), (35, 38, 46, 255))
    draw = ImageDraw.Draw(img)
    # Draw simple play triangle in center
    cx, cy = width // 2, height // 2
    size = 20
    triangle = [(cx - size // 2, cy - size), (cx - size // 2, cy + size), (cx + size, cy)]
    draw.polygon(triangle, fill=(120, 125, 140, 255))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(width, height))

class ThumbnailLoader:
    """Asynchronously loads images from URLs and returns CTkImages."""

    @classmethod
    def load_async(
        cls,
        url: str,
        target_size: Tuple[int, int],
        on_loaded: Callable[[ctk.CTkImage], None],
        placeholder: Optional[ctk.CTkImage] = None
    ) -> None:
        if not url:
            if placeholder:
                on_loaded(placeholder)
            return

        cache_key = f"{url}_{target_size[0]}x{target_size[1]}"
        if cache_key in _IMAGE_CACHE:
            on_loaded(_IMAGE_CACHE[cache_key])
            return

        def worker():
            try:
                resp = requests.get(url, timeout=10)
                if resp.status_code == 200:
                    raw_img = Image.open(io.BytesIO(resp.content))
                    # Resize keeping aspect ratio or fit
                    raw_img = raw_img.convert("RGBA")
                    raw_img = raw_img.resize(target_size, Image.Resampling.LANCZOS)
                    ctk_img = ctk.CTkImage(light_image=raw_img, dark_image=raw_img, size=target_size)
                    _IMAGE_CACHE[cache_key] = ctk_img
                    on_loaded(ctk_img)
                else:
                    if placeholder:
                        on_loaded(placeholder)
            except Exception:
                if placeholder:
                    on_loaded(placeholder)

        t = threading.Thread(target=worker, daemon=True)
        t.start()
