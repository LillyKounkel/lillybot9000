from tkinter import Tk

from src.ui import PhotoAppUi


def main():
    root = Tk()
    PhotoAppUi(root)
    root.mainloop()


if __name__ == "__main__":
    main()