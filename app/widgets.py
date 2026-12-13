import customtkinter as ctk
from . import theme as T


def button(parent, text, command=None, kind="ghost", width=140, height=42, **kw):
    """Единая фабрика кнопок: скругление, тонкая рамка, подсветка при наведении."""
    style = dict(T.KINDS[kind])
    style.update(kw)
    return ctk.CTkButton(parent, text=text, command=command, width=width, height=height,
                         corner_radius=14, border_width=1, font=(T.FONT, 14, "bold"), **style)


def card(parent, **kw):
    return ctk.CTkFrame(parent, fg_color=T.PANEL, corner_radius=20, border_width=1,
                        border_color=T.BORDER, **kw)


def label(parent, text, size=14, color=None, bold=False, **kw):
    return ctk.CTkLabel(parent, text=text, text_color=color or T.TEXT,
                        font=(T.FONT, size, "bold" if bold else "normal"), **kw)
