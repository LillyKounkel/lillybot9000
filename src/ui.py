from tkinter import Frame, Label, Button, Entry, Scale, HORIZONTAL, ttk
from tkinter.filedialog import askopenfilename
from contextlib import contextmanager
from pillow_heif import register_heif_opener

from PIL import ImageTk
from ctkdlib.custom_widgets import CTkRangeSlider

register_heif_opener()

from src.business_logic import bl_handler, DEFAULT_TOOL, SLIDER, RANGE, RGB_SELECT, NO_CONTROL


# this is used for visual grouping with 'with'
@contextmanager
def group(widget):
    yield widget


class PhotoAppUi:

    def __init__(self, root):
        self.root = root
        self.root.geometry("900x650")

        self.bl = bl_handler(self)

        self.create_widgets()
        self.combo_tool_select.set(DEFAULT_TOOL)
        self.update_layout()

    # ------------------------------------------------------------------
    # widget creation (no placement here; placement lives in update_layout)
    # ------------------------------------------------------------------
    def create_widgets(self):

        self.combo_tool_select = ttk.Combobox(self.root, state="readonly", height=20)
        self.combo_tool_select['values'] = self.bl.tool_names()
        self.combo_tool_select.bind("<<ComboboxSelected>>", self.update_layout)

        # this is the image display for the editor
        self.label_edited_image = Label(self.root)

        # for the rand based functions to regenerate new mappings
        self.button_remix = Button(self.root, text='remix', command=self.bl.update_image)

        # top of screen displays which tool is selected
        self.label_tool = Label(self.root, text=f"      Selected: {DEFAULT_TOOL}       ")

        # displays slider value
        self.label_value = Label(self.root, text=f"{DEFAULT_TOOL}: 0", font=("Arial", 12))

        self.slider = Scale(
            self.root,
            from_=0,
            to=255,
            orient=HORIZONTAL,
            length=500,
            command=self.bl.slider_handler
        )

        # allows user to type value instead of manually moving slider
        self.entry_box_slider = Entry(self.root, width=8, font=("Arial", 12))
        self.entry_box_slider.bind("<Return>", self.on_slider_entry_submit)

        self.slider_range = CTkRangeSlider(
            self.root,
            from_=0,
            to=255,
            width=500,
            command=self.bl.range_handler)

        # button for selecting file to edit
        self.button_open_image = Button(self.root, text='open image', command=self.bl.open_image,
                                        bg='pink', fg='white')

        # save frame and included pieces
        self.frame_save = Frame(self.root)
        with group(self.frame_save) as parent:
            self.entry_box_save = Entry(parent, width=30, font=("Arial", 12))
            self.entry_box_save.grid(row=0, column=0)

            self.button_quit = Button(
                parent, 
                text='Save Image As: {filename}.png', 
                command=lambda: self.bl.save_img(self.entry_box_save.get())
            )
            self.button_quit.grid(row=1, column=0)

            self.button_apply = Button(parent, text="apply changes", command=self.bl.apply_changes)
            self.button_apply.grid(row=2, column=0)

            self.button_back = Button(parent, text="<--", command=self.bl.go_back)
            self.button_back.grid(row=3, column=0, sticky='w')

            self.button_forward = Button(parent, text="-->", command=self.bl.go_forward)
            self.button_forward.grid(row=3, column=0, sticky='e')

        # rgb select frame and R G B & U buttons
        self.frame_rgb_sliders = Frame(self.root)
        with group(self.frame_rgb_sliders) as parent:
            self.label_R_val = Label(parent, text="R", font=("Arial", 12))
            self.rslider_R = CTkRangeSlider(
                        parent,
                        from_=1,
                        to=255,
                        width=250,
                        command=lambda vals: self.bl.rgb_slider_handler(vals, 0)
                    )

            self.label_G_val = Label(parent, text="G", font=("Arial", 12))
            self.rslider_G = CTkRangeSlider(
                        parent,
                        from_=1,
                        to=255,
                        width=250,
                        command=lambda vals: self.bl.rgb_slider_handler(vals, 1)
                    )

            self.label_B_val = Label(parent, text="B", font=("Arial", 12))
            self.rslider_B = CTkRangeSlider(
                        parent,
                        from_=1,
                        to=255,
                        width=250,
                        command=lambda vals: self.bl.rgb_slider_handler(vals, 2)
                    )

            self.slider_R = Scale(
                parent,
                from_=0,
                to=255,
                orient=HORIZONTAL,
                label="R",
                length=250,
                command=lambda val: self.bl.rgb_slider_handler(val, 0)
            )

            self.slider_G = Scale(
                parent,
                from_=0,
                to=255,
                orient=HORIZONTAL,
                label="G",
                length=250,
                command=lambda val: self.bl.rgb_slider_handler(val, 1)
            )

            self.slider_B = Scale(
                parent,
                from_=0,
                to=255,
                orient=HORIZONTAL,
                label="B",
                length=250,
                command=lambda val: self.bl.rgb_slider_handler(val, 2)
            )



    # ------------------------------------------------------------------
    # layout (driven by the selected tool's ToolSpec)
    # ------------------------------------------------------------------
    def update_layout(self, event=None):
        # event comes from the combobox binding and is not needed
        """
            0 1 2
          0 c t
          1   v r
          2   s b
          3   I f
          4   o q
        """
        tool = self.combo_tool_select.get()
        self.bl.set_tool(tool)
        spec = self.bl.tool_spec

        self.label_tool.config(text=f"      Selected: {tool}       ")
        self.label_value.config(text=f"{tool}: ")

        # always visible
        self.combo_tool_select.grid(row=0, column=0)        # c
        self.label_tool.grid(row=0, column=1)               # t
        self.label_edited_image.grid(row=3, column=1)       # I for image
        self.frame_save.grid(row=4, column=2)               # q for quit
        self.button_open_image.grid(row=4, column=1)        # o

        # reset optional widgets, then show what this tool needs
        self.label_value.grid_remove()
        self.slider.grid_remove()
        self.entry_box_slider.grid_remove()
        self.slider_range.grid_remove()
        self.button_remix.grid_remove()
        self.frame_rgb_sliders.grid_remove()

        if spec.control == SLIDER:
            self.slider.config(from_=spec.slider_min, to=spec.slider_max)
            self.label_value.grid(row=1, column=1)          # v
            self.slider.grid(row=2, column=1)               # s
            self.entry_box_slider.grid(row=2, column=2, sticky='sw')     # b
        elif spec.control == RANGE:
            self.slider.config(from_=0, to=255)
            self.label_value.grid(row=1, column=1)          # v
            self.slider_range.grid(row=2, column=1)         # s
        else:
            # move all items up to compensate for removed slider value and slider widgets
            self.slider.config(from_=0, to=255)
            self.label_edited_image.grid(row=1, column=1)   # I for image
            self.button_open_image.grid(row=2, column=1)    # o

        if spec.rgbr == True or spec.rgbs == True:
            self.frame_rgb_sliders.grid(row=3, column=0)

            if spec.rgbr == True:
                self.slider_R.grid_remove()
                self.slider_G.grid_remove()
                self.slider_B.grid_remove()
                self.label_R_val.grid(row=0, column=0)
                self.label_G_val.grid(row=1, column=0)
                self.label_B_val.grid(row=2, column=0)
                self.rslider_R.grid(row=0, column=1)
                self.rslider_G.grid(row=1, column=1)
                self.rslider_B.grid(row=2, column=1)
            else:
                self.label_R_val.grid_remove()
                self.label_G_val.grid_remove()
                self.label_B_val.grid_remove()
                self.rslider_R.grid_remove()
                self.rslider_G.grid_remove()
                self.rslider_B.grid_remove()
                self.slider_R.grid(row=0, column=0)
                self.slider_G.grid(row=1, column=0)
                self.slider_B.grid(row=2, column=0)

        if spec.remix:
            self.button_remix.grid(row=1, column=2)         # r

        self.bl.update_image()

    # ------------------------------------------------------------------
    # callbacks that need widget access, then hand off to business logic
    # ------------------------------------------------------------------
    def on_slider_entry_submit(self, event):
        self.bl.slider_entry_submit(self.entry_box_slider.get())

    # ------------------------------------------------------------------
    # methods the business logic calls back into
    # ------------------------------------------------------------------
    def update_disp_img(self, new_img):
        my_Img = ImageTk.PhotoImage(new_img)
        self.label_edited_image.configure(image=my_Img)
        self.label_edited_image.image = my_Img  # keep a reference so it isn't garbage collected

    def set_value_label(self, text):
        self.label_value.config(text=text)

    def save_fail_handler(self):
        # nothing to save yet; hook for a future messagebox / status line
        pass