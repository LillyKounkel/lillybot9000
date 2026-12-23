from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import numpy as np
from tkinter import filedialog
from PIL import Image, ImageOps

from src.pixel_funcs import pf_handler

DEFAULT_TOOL = "contrast"
MAX_DISPLAY_SIZE = (800, 600)

# every saved image is written to each of these folders
SAVE_DIRECTORIES = [
    Path("post-photos"),
    Path(r"C:\Users\lilly\iCloudPhotos\Photos"),
]

# which input control a tool needs
NO_CONTROL = "none"
SLIDER = "slider"
RANGE = "range"
RGB_SELECT = "rgb_select"


@dataclass(frozen=True)
class ToolSpec:
    """Everything the app needs to know about a tool, in one place."""
    func: Optional[str]            # name of the pf_handler method (None = no per-pixel op)
    control: str = NO_CONTROL      # NO_CONTROL, SLIDER or RANGE
    slider_min: int = 0
    slider_max: int = 255
    rgbr: bool = False
    rgbs: bool = False
    grayscale: bool = False        # convert image to "L" before applying
    remix: bool = False            # show the "remix" button (random tools)
    lib: str = "pil"


# Order here is the order shown in the dropdown.
# Adding a tool = write the function in pixel_funcs.py + add one line here.
TOOL_SPECS = {
    "contrast":    ToolSpec("contrast", SLIDER),
    "singleout":   ToolSpec("singleout", SLIDER),
    "brightness":  ToolSpec("brightness", SLIDER),
    "randfill":    ToolSpec("randfill", RANGE, remix=True),
    "randmove":    ToolSpec("randmove", SLIDER, remix=True),
    "sinwave":     ToolSpec("sinwave"),
    "color_max":   ToolSpec("max_value", SLIDER),
    "BW_max":      ToolSpec("max_value", SLIDER, grayscale=True),
    "BW_chunk":    ToolSpec("chunk", SLIDER, 2, 63, grayscale=True),
    "color_chunk": ToolSpec("chunk", SLIDER, 2, 63),
    "invert":      ToolSpec("invert"),
    "BW":          ToolSpec(None, grayscale=True),
    "iso_channel": ToolSpec("iso_channel", NO_CONTROL, rgbs=True, lib="np"),
    "u_randfill":  ToolSpec("u_randfill", RANGE, remix=True, rgbr=True, lib="np"),
    "u_randmove":  ToolSpec("u_randmove", NO_CONTROL, remix=True, rgbr=True, lib="np"), 
    "deinterleave": ToolSpec("deinterleave", SLIDER, 1, 128, lib="np"),
    "interleave":  ToolSpec("interleave", NO_CONTROL, 1, 128, lib="np"),
}


class bl_handler:
    """Application state + logic. Never touches widgets directly:
    it talks to the UI only through ui_object.update_disp_img,
    ui_object.set_value_label and ui_object.save_fail_handler."""

    def __init__(self, ui_object):
        self.ui_object = ui_object
        self.pf = pf_handler()

        self.tool = DEFAULT_TOOL
        self.output_img = None 

        # undo/redo: list of committed images, plus index of the current one
        self._history = []
        self._history_idx = -1

    # ---------- state accessors ----------

    @property
    def opened_img(self):
        """The image the current tool is applied to (None until one is opened)."""
        if not self._history:
            return None
        return self._history[self._history_idx]

    @property
    def tool_spec(self):
        return TOOL_SPECS[self.tool]

    @staticmethod
    def tool_names():
        return tuple(TOOL_SPECS)

    def set_tool(self, tool_name):
        self.tool = tool_name

    # ---------- image pipeline ----------

    def update_image(self):
        if self.opened_img is None:
            return

        spec = self.tool_spec
        edit_image = self.opened_img.copy().convert("RGB")

        if spec.grayscale:
            edit_image = edit_image.convert("L")

        
        if spec.func is not None:
            func = getattr(self.pf, spec.func)
            if spec.grayscale:
                edit_image = Image.eval(edit_image, func)
            elif spec.lib == "pil":
                # Evaluate each band separately so each gets a unique random lookup table
                bands = [Image.eval(band, func) for band in edit_image.split()]
                edit_image = Image.merge("RGB", bands)
            else: # spec.lib = "np"
                edit_image = (func(np.array(edit_image.convert("RGB"))))

        self.output_img = edit_image
        self.ui_object.update_disp_img(edit_image)

    # ---------- input handlers ----------

    def slider_handler(self, value):
        self.pf.slider_val = int(float(value))
        self.ui_object.set_value_label(f"{self.tool}: {self.pf.slider_val}")
        self.update_image()

    def slider_entry_submit(self, text):
        self.slider_handler(text)

    def range_handler(self, values):
        self.pf.left_slider_val = int(float(values[0]))
        self.pf.right_slider_val = int(float(values[1]))
        self.ui_object.set_value_label(
            f"{self.tool}: {self.pf.left_slider_val} - {self.pf.right_slider_val}"
        )
        self.update_image()

    def rgb_select(self, selection):
        self.pf.rgb_selection = selection
        self.update_image()

    def rgb_slider_handler(self, vals, selection):
        if type(vals) == tuple:
            self.pf.rgb_sliders_lower_arr[selection] = vals[0]
            self.pf.rgb_sliders_upper_arr[selection] = vals[1]
        else:
            self.pf.rgb_sliders_arr[selection] = int(float(vals))
        self.update_image()

    # ---------- files ----------

    def open_image(self):
        path = filedialog.askopenfilename()
        if path:
            img = Image.open(path)
            img = ImageOps.exif_transpose(img)
            img.thumbnail(MAX_DISPLAY_SIZE, Image.Resampling.LANCZOS)

            self._history = [img]
            self._history_idx = 0
            self.output_img = None
            self.ui_object.update_disp_img(img)

    def save_img(self, filename):
        if self.output_img is None:
            return

        try:
            with open("user_save_dirs.txt", "r", encoding="utf-8") as file:
                for directory in file.read().split():
                    self.output_img.save(directory + "/" + f"{filename}.png", format="PNG", compress_level=0)

        except FileNotFoundError:
            path = filedialog.askdirectory()
            if path:
                with open("user_save_dirs.txt", "w", encoding="utf-8") as file:
                    file.write(f"{path}")
                    self.output_img.save(path + "/" + f"{filename}.png", format="PNG", compress_level=0)

    # ---------- history ----------

    def apply_changes(self):
        """Commit the current output as the new working image."""
        if self.output_img is None or self.opened_img is None:
            return
        del self._history[self._history_idx + 1:]   # drop any redo states
        self._history.append(self.output_img)
        self._history_idx += 1

    def go_back(self):
        if self._history_idx > 0:
            self._history_idx -= 1
            self.update_image()

    def go_forward(self):
        if self._history_idx < len(self._history) - 1:
            self._history_idx += 1
            self.update_image()