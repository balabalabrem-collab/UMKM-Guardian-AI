"""Material Symbols Rounded icon system untuk UMKM Guardian AI.

Menggunakan Google Fonts Material Symbols Rounded CDN.
Penggunaan:
    from lib import icons
    st.markdown(icons.icon_store(28, "#7BAE7F"), unsafe_allow_html=True)
"""
from __future__ import annotations


def _icon(name: str, size: int = 24, color: str = "#7BAE7F", fill: bool = False) -> str:
    """Bungkus nama ikon menjadi elemen <span class="material-symbols-rounded">."""
    fill_setting = "1" if fill else "0"
    return (
        f'<span class="material-symbols-rounded" style="'
        f'font-size:{size}px; color:{color}; display:inline-block; '
        f'vertical-align:middle; line-height:1; font-variation-settings: \'FILL\' {fill_setting}">'
        f'{name}</span>'
    )


# ─── Business / Store ─────────────────────────────────────────────
def icon_store(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("storefront", s, c)


def icon_shopping_bag(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("shopping_bag", s, c)


def icon_truck(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("local_shipping", s, c)


def icon_shield(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("shield", s, c)


def icon_target(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("track_changes", s, c)


def icon_zap(s: int = 24, c: str = "#C97B63") -> str:
    return _icon("bolt", s, c, fill=True)


def icon_dollar_sign(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("attach_money", s, c)


def icon_alert_triangle(s: int = 24, c: str = "#E26D5C") -> str:
    return _icon("warning", s, c, fill=True)


def icon_clock(s: int = 24, c: str = "#C97B63") -> str:
    return _icon("schedule", s, c)


def icon_wallet(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("account_balance_wallet", s, c)


def icon_trending_up(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("trending_up", s, c)


def icon_trending_down(s: int = 24, c: str = "#E26D5C") -> str:
    return _icon("trending_down", s, c)


def icon_bell(s: int = 24, c: str = "#C97B63") -> str:
    return _icon("notifications", s, c, fill=True)


def icon_arrow_up_circle(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("arrow_circle_up", s, c, fill=True)


def icon_arrow_down_circle(s: int = 24, c: str = "#E26D5C") -> str:
    return _icon("arrow_circle_down", s, c, fill=True)


def icon_credit_card(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("credit_card", s, c)


def icon_receipt(s: int = 24, c: str = "#6D8B74") -> str:
    return _icon("receipt_long", s, c)


def icon_brain(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("psychology", s, c)


def icon_bar_chart(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("bar_chart", s, c)


def icon_pie_chart(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("pie_chart", s, c)


def icon_refresh(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("sync", s, c)


def icon_check_circle(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("check_circle", s, c, fill=True)


def icon_hourglass(s: int = 24, c: str = "#C97B63") -> str:
    return _icon("hourglass_empty", s, c)


def icon_package(s: int = 24, c: str = "#7BAE7F") -> str:
    return _icon("package", s, c)


def dot(c: str = "#7BAE7F", s: int = 12) -> str:
    return _icon("circle", s, c, fill=True)
