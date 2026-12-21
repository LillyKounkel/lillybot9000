import numpy as np
import random as rand
from PIL import Image, ImageOps

class pf_handler:
    """
    Per-pixel-value functions and the parameters they read.

    Every tool takes a single channel value (0-255) and returns a new value,
    so each one can be handed directly to PIL's Image.eval.
    To add a tool: write the method here, then register it in
    business_logic.TOOL_SPECS.
    """

    def __init__(self):
        # set by the UI (via business_logic) and read by the tools below
        self.slider_val = 0
        self.left_slider_val = 0
        self.right_slider_val = 255
        self.rgb_selection = None
        self.image = None
        self.rgb_sliders_lower_arr = [0, 0, 0]
        self.rgb_sliders_upper_arr = [256, 256, 256]

    # sigmoid over value x with modulator a
    @staticmethod
    def sigmoid(x, a):
        return (-1 / (1 + np.exp(a * (x - 127)))) + 1

    # adjust contrast of image by applying sigmoid
    # to move pixel values towards their respective extremes
    def contrast(self, pIn):
        conVal = self.slider_val / 1000
        if conVal == 0:
            return pIn

        pOut = self.sigmoid(pIn, conVal) * 255
        return pOut

    def brightness(self, pIn):
        return max(0, min((pIn + (self.slider_val - 127)), 255))

    # replace each value from 0-255 with another value from 0-255
    # slider allows for lower or higher values to remain unchanged
    def randfill(self, pIn):
        if self.left_slider_val <= pIn <= self.right_slider_val:
            return pIn
        else:
            return rand.randint(0, 255)

    # move the values of pIn slightly by random amounts
    def randmove(self, pIn):
        alternator = self.slider_val / 255
        return max(0, min(pIn + (alternator * rand.randint(-255, 255)), 255))

    # apply a sin wave to each of the values 0-255
    def old_sinwave(self, pIn):
        pOut = (np.sin(pIn) * 255)
        return pOut

    # apply a sin wave to each of the values 0-255
    def sinwave(self, pIn):
        pOut = (np.sin(pIn * 0.02463) + 1) * 127.5
        return pOut

    # move each color (RGB value) to the maximum/minimum it is closer to
    def max_value(self, pIn):
        if pIn > (255 - self.slider_val):
            return 255
        else:
            return 0

    # group pixels together by their neighbors into clumpsize = slider_val
    def chunk(self, pIn):
        if self.slider_val <= 1:
            return 127

        boundary_arr = [255 * i // self.slider_val for i in range(self.slider_val + 1)]

        for j in range(len(boundary_arr) - 1):
            if boundary_arr[j] <= pIn <= boundary_arr[j + 1]:
                if boundary_arr[j] == 0:
                    return 0
                elif boundary_arr[j + 1] == 255:
                    return 255
                return (boundary_arr[j] + boundary_arr[j + 1]) // 2

    # eliminates a single value to black
    def singleout(self, pIn):
        if pIn == self.slider_val:
            return 0
        else:
            return pIn

    # flip all values (0->255 etc.)
    def invert(self, pIn):
        return 255 - pIn

    def iso_channel(self, pixelmap):
        # Map the channel to keep -> the indices of the two channels to zero out
        # Index 0 = Red, Index 1 = Green, Index 2 = Blue
        zero_out_map = {
            "r": [1, 2],  # keep Red, zero Green and Blue
            "g": [0, 2],  # keep Green, zero Red and Blue
            "b": [0, 1],  # keep Blue, zero Red and Green
        }
        
        # Set the other two channels to 0 across all rows (:) and columns (:)
        pixelmap[:, :, zero_out_map[self.rgb_selection]] = 0
        
        return Image.fromarray(pixelmap)

    def u_randfill(self, pixelmap):
        for c in range(3):  # 0 = Red, 1 = Green, 2 = Blue
            channel = pixelmap[:, :, c]

            mask = (pixelmap[:, :, c] >= self.left_slider_val) & (pixelmap[:, :, c] <= self.right_slider_val)
            
            random_vals = np.random.randint(
                self.rgb_sliders_lower_arr[c], self.rgb_sliders_upper_arr[c], 
                size=channel.shape, 
                dtype=np.uint8)
            
            # 3. Copy the channel and replace only the pixels where mask is True
            pixelmap[:, :, c][mask] = random_vals[mask]

            
        return Image.fromarray(pixelmap)

    def u_randmove(self, pixelmap):  
        for c in range(3):  # 0 = Red, 1 = Green, 2 = Blue
            noise = np.random.randint(-self.slider_val, self.slider_val+1, size=pixelmap[:, :, c].shape)
            noise = noise * (self.rgb_sliders_arr[c] / 255)
            pixelmap[:, :, c] = np.clip(pixelmap[:, :, c].astype(np.int16) + noise, 0, 255).astype(np.uint8)
            
        return Image.fromarray(pixelmap)

    """def deinterleave(self, a, n=2):
        ""Group pixels by (row % n, col % n) into n x n contiguous blocks.
        Works for (H, W) or (H, W, C) arrays. H and W must be divisible by n.""
        H, W = a.shape[:2]
        rest = a.shape[2:]
        a = a.reshape(H // n, n, W // n, n, *rest)       # axes: (h, i, w, j, ...)
        a = a.transpose(1, 0, 3, 2, *range(4, a.ndim))   # axes: (i, h, j, w, ...)
        return  Image.fromarray(a.reshape(H, W, *rest))"""

    def deinterleave(self, a, n=2, b=1):
        """Gather b x b blocks by (block_row % n, block_col % n) into n x n groups.
        n = period of the pattern (in blocks), b = block size (in pixels).
        Works for (H, W) or (H, W, C). H and W must be divisible by n * b."""
        b = self.slider_val
        H, W = a.shape[:2]
        rest = a.shape[2:]
        if H % (n * b) or W % (n * b):
            return self.image

        
        # axes: (h, i, bh, w, j, bw, ...)
        #   h/w   = which repeat of the pattern
        #   i/j   = which block within the pattern (the thing we group by)
        #   bh/bw = position inside the block
        a = a.reshape(H // (n * b), n, b, W // (n * b), n, b, *rest)
        a = a.transpose(1, 0, 2, 4, 3, 5, *range(6, a.ndim))   # -> (i, h, bh, j, w, bw, ...)

        self.image = Image.fromarray(a.reshape(H, W, *rest))
        return self.image

    def interleave(self, a, n=2):
        H, W = a.shape[:2]
        rest = a.shape[2:]
        a = a.reshape(n, H // n, n, W // n, *rest)       # axes: (i, h, j, w, ...)
        a = a.transpose(1, 0, 3, 2, *range(4, a.ndim))   # axes: (h, i, w, j, ...)
        return  Image.fromarray(a.reshape(H, W, *rest))

"""
        # 1. Edit a single pixel at y=50, x=100 (Note: NumPy uses [row, col] / [y, x])
        pixels[50, 100] = [255, 0, 0]  # Set to pure red

        # 2. Edit a specific rectangular region (y from 10 to 60, x from 20 to 80)
        pixels[10:60, 20:80] = [0, 255, 0]  # Set region to green

        # 3. Edit pixels based on a condition (e.g., turn bright pixels blue)
        # Checks where Red > 200 and Green > 200
        mask = (pixels[:, :, 0] > 200) & (pixels[:, :, 1] > 200)
        pixels[mask] = [0, 0, 255]
"""
