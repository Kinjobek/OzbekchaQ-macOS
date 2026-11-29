<p align="center">
  <img src="icon.png" alt="Oʻzbekcha Q icon" width="128" height="128">
</p>

# Oʻzbekcha Q (Lotin) — macOS klaviatura terilmasi

Apple’ning standart **Turkish Q (`Turkish-QWERTY-PC`)** joylashuvi toʻliq saqlangan holda, oʻzbek lotin yozuvi uchun moslashtirilgan macOS klaviatura terilmasi.

## Oʻzgartirilgan tugmalar

| Turkcha Q tugmasi | Keycode | Oddiy | Shift | Caps Lock | Unicode |
|---|---:|---|---|---|---|
| `ö` / `Ö` | `43` | `oʻ` | `Oʻ` | `Oʻ` | `o`/`O` + `U+02BB` |
| `ğ` / `Ğ` | `33` | `gʻ` | `Gʻ` | `Gʻ` | `g`/`G` + `U+02BB` |
| `ç` / `Ç` | `47` | `ch` | `Ch` | `CH` | `ch` / `Ch` / `CH` |
| `ş` / `Ş` | `41` | `sh` | `Sh` | `SH` | `sh` / `Sh` / `SH` |
| `"` / `é` | `10` | `ʼ` | `'` | `ʼ` | `U+02BC` / `U+0027` |
| `ü` / `Ü` | `30` | `“` | `”` | `“` | `U+201C` / `U+201D` |
| `i` / `İ` | `39` | `ʻ` | `ʻ` | `ʻ` | `U+02BB` |
| `ı` / `I` | `34` | `i` | `I` | `I` | `U+0069` / `U+0049` |

> **Qoʻshimcha qulaylik:** Oddiy toʻgʻri qoʻshtirnoq `"` (`U+0022`) yoʻqolib ketmasligi uchun **Shift + Option + `10`** (oldingi `"` tugmasi) ga joylashtirilgan. Boshqa barcha tugmalar (shu jumladan `Option`, `Shift+Option`, `Command`, `Control` va oʻlik tugmalar) Turkcha Q bilan 100% bir xil.

## Oʻrnatish (macOS)

```bash
git clone https://github.com/Kinjobek/OzbekchaQ-macOS.git
cd OzbekchaQ-macOS
chmod +x install.sh
./install.sh
```

Skript `OzbekchaQ.bundle` faylini `~/Library/Keyboard Layouts` papkasiga oʻrnatadi.

Soʻngra:
1. **System Settings → Keyboard → Text Input → Input Sources → Edit… → `+`**
2. **Uzbek** (yoki **Others**) boʻlimidan **Oʻzbekcha Q** (*Uzbek Q*) ni tanlang.
3. Agar roʻyxatda yoki menyu panelida ikonka darhol koʻrinmasa, macOS’dan chiqib qayta kiring (**Log Out → Log In**).

## Qayta yigʻish (Build)

```bash
python3 generate_icon.py
python3 build_layout.py
```

## Litsenziya

[MIT](LICENSE)
