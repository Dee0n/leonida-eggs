"""Оформление листка GTA 5: правила поверх общих стилей build.py. Свои цвета и шрифты, без ресурсов игры."""

# цвета трёх героев: Майкл, Франклин, Тревор
M, F, T = "#65b4d4", "#8fce8f", "#f5a15a"

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@400;500;600&family=Roboto:wght@400;500;700&display=swap&subset=cyrillic" rel="stylesheet">\n')

# меню паузы пятой части: серый размытый фон, раздельные чёрные плашки, белая выбранная строка, цветная полоса над вкладкой
MODERN = f"""
  :root {{ --water: #101214; --water2: #0b0c0e; --panel: rgba(0, 0, 0, .62); --panel2: rgba(0, 0, 0, .7); --line: rgba(255,255,255,.1);
          --text: #fff; --mute: #b4bac0; --sel: #f2f2f2; --seltext: #000; --pink: {M}; --ok: {F}; --warn: {T};
          --ui: "Oswald", "Arial Narrow", Arial, sans-serif; --body: "Roboto", Arial, sans-serif; }}
  body {{ background: linear-gradient(160deg, #5b6670 0%, #39424a 40%, #20262b 100%); }}
  .app {{ max-width: 1240px; padding-top: 22px; gap: 6px; }}
  .hud {{ align-items: flex-end; padding-bottom: 8px; }}
  .hud .l {{ font: 600 34px/1 var(--ui); text-transform: none; letter-spacing: 0; text-shadow: 0 2px 3px rgba(0,0,0,.45); }}
  .hud .l small {{ font: 400 14px var(--ui); color: #dfe4e8; }}
  .hud .r {{ font-weight: 500; text-shadow: 0 1px 2px rgba(0,0,0,.5); }} .hud .r a {{ text-transform: none; font-weight: 500; }}
  .tabs {{ background: none; padding: 0; gap: 4px; }}
  .tab {{ flex: 1 1 0; position: relative; background: rgba(0,0,0,.72); color: #fff; font: 400 16px var(--ui); text-transform: none;
         letter-spacing: .01em; padding: 12px 8px 9px; white-space: nowrap; }}
  .tab:before {{ content: ""; position: absolute; left: 0; right: 0; top: 0; height: 4px; background: {M}; opacity: .35; }}
  .tab:nth-child(3n+2):before {{ background: {F}; }} .tab:nth-child(3n):before {{ background: {T}; }}
  .tab:hover {{ background: rgba(0,0,0,.85); }}
  .tab[aria-selected="true"] {{ background: var(--sel); color: #000; }} .tab[aria-selected="true"]:before {{ opacity: 1; }}
  .tab b {{ opacity: .6; }}
  .main {{ gap: 6px; }}
  .list {{ background: none; }}
  .search {{ background: var(--panel); border: 0; margin-bottom: 4px; }}
  .search input {{ border-radius: 0; }}
  .hideline {{ text-transform: none; font-weight: 400; }}
  ul.items {{ padding: 0; scrollbar-color: #8a949c transparent; }}
  .grp {{ background: rgba(0,0,0,.82); margin: 0 0 2px; padding: 6px 14px; font: 500 14px var(--ui); text-transform: none; letter-spacing: .01em; color: {M}; }}
  .it {{ background: var(--panel); margin-bottom: 2px; padding: 8px 14px; font: 400 17px/1.3 var(--body); letter-spacing: 0; }}
  .it:not(.on):hover {{ background: rgba(0,0,0,.8); }}
  .it .mk {{ border-width: 1px; }}
  .it.on .mk {{ border-color: #555; color: #2d7a2d; }} .it.on.done .k {{ color: #555; }}
  .detail {{ border-top: 4px solid {M}; }}
  .det h2 {{ font: 500 32px/1.15 var(--ui); text-transform: none; letter-spacing: 0; }}
  .det .where {{ font: 400 16px var(--ui); text-transform: none; letter-spacing: 0; }}
  .det .where a {{ color: inherit; }}
  .det .mkbig {{ border: 0; background: rgba(255,255,255,.14); font: 500 17px var(--ui); text-transform: none; }}
  .det .mkbig[aria-checked="true"] {{ background: {F}; }}
  .prompts {{ font: 400 15px var(--ui); text-transform: none; text-shadow: 0 1px 2px rgba(0,0,0,.5); }}
  .new {{ color: {T}; }}
  .mkbox {{ background: #17191c; border-top: 4px solid {M}; }} .mkt {{ font: 500 24px var(--ui); text-transform: none; }}
  .mkbox input {{ background: #000; }}
  @media (max-width: 820px) {{
    body, .detail {{ background: #1c2024; }}
    .app {{ padding-top: 0; }}
    .hud {{ background: #0c0d0f; align-items: center; padding: calc(6px + env(safe-area-inset-top, 0px)) 14px 6px; border-bottom: 3px solid;
            border-image: linear-gradient(90deg, {M} 33.3%, {F} 33.3% 66.6%, {T} 66.6%) 1; }}
    .hud .l {{ font-size: 18px; }}
    .tabs {{ padding: 4px; }} .tab {{ white-space: normal; font-size: 15px; padding: 8px 4px 4px; }}
    .search {{ background: #1c2024; margin: 0; }}
    .grp {{ background: #0c0d0f; margin: 0; color: {M}; }}
    .it {{ background: none; margin: 0; padding: 10px 16px; }}
    .it.on {{ background: rgba(255,255,255,.08); }} .it.on .mk {{ border-color: var(--mute); color: var(--ok); }} .it.on.done .k {{ color: var(--mute); }}
    .det h2 {{ font-size: 27px; }}
    .mnav {{ background: #0c0d0f; }} .mnav button {{ background: #2a2f34; font: 500 16px var(--ui); text-transform: none; }}
    .mnav button.close {{ background: var(--sel); color: #000; }}
  }}
"""

MODERN_PRINT = f"""
  body {{ color: #111; font-family: "Roboto", Arial, sans-serif; }}
  .hud {{ background: #111; border-bottom: 1.4mm solid; border-image: linear-gradient(90deg, {M} 33.3%, {F} 33.3% 66.6%, {T} 66.6%) 1; padding-bottom: 2mm; }}
  .hud h1 {{ font: 600 21pt/1 "Oswald", Arial, sans-serif; text-transform: none; }}
  .hud .meta, .hud .tabs span, .legend, h3 {{ font-family: "Oswald", Arial, sans-serif; font-weight: 400; text-transform: none; letter-spacing: 0; }}
  .hud .meta b {{ color: {F}; }} .hud .tabs span:first-child {{ background: #f2f2f2; color: #000; }}
  h2 {{ font: 500 11.5pt/1 "Oswald", Arial, sans-serif; text-transform: none; letter-spacing: 0; background: #111; border-left-color: {M}; }}
  .e .k {{ font: 700 9.2pt/1.25 "Roboto", Arial, sans-serif; }}
"""

# сайт с кодами образца 2013 года: тёмный, с полосой в три цвета
OLD = f"""
  body {{ background: #23272b; }}
  a {{ color: #1d6a8f; }} a:visited {{ color: #55477a; }} a:hover {{ color: #c8641a; }}
  .main {{ border-color: #000; }}
  .top {{ background: linear-gradient(#2c3136, #0c0d0f); border-bottom: 4px solid; border-image: linear-gradient(90deg, {M} 33.3%, {F} 33.3% 66.6%, {T} 66.6%) 1; }}
  .logo {{ color: #fff; letter-spacing: 0; text-shadow: 0 2px 2px #000; }} .logo span {{ color: {F}; }} .logo small {{ color: #9aa3ab; }}
  .slogan {{ color: #c9d0d6; }}
  .navbar {{ background: #17191c; border-color: #000; }} .navbar a:hover {{ color: {T}; }} .navbar span {{ color: #59626a; }}
  .ticker {{ background: #e9edf0; border-color: #c3cad0; }} .ticker b {{ color: #b4530f; }}
  .left {{ background: #dfe3e6; border-color: #aab2b9; }}
  .box {{ border-color: #8d969e; background: #f6f7f8; }} .box .bt, .mkt {{ background: #2c3136; border-left: 4px solid {F}; }}
  .bar {{ border-color: #8d969e; }} .bar i {{ background: #3f8f3f; }}
  .cnt.c1 {{ color: {F}; }} .cnt.c2 {{ background: {T}; color: #000; }}
  h1 {{ color: #17191c; }}
  .intro {{ background: #f2f4f5; border: 1px solid #c3cad0; border-left: 4px solid {M}; }}
  .codes, .codes th, .codes td {{ border-color: #b4bcc3; }}
  .codes .sech {{ background: #17191c; color: #fff; letter-spacing: 0; text-transform: none; font-size: 13px; border-left: 4px solid {M}; }}
  .codes .colh {{ background: #e3e7ea; }} .codes .sub {{ background: #fbe9d8; color: #7a3d0a; }} .codes tr.r1 td {{ background: #f3f5f6; }}
  .tag {{ color: #3f8f3f; }} .code {{ color: #b4530f; }} .new {{ background: #c8641a; }}
  .foot {{ background: #0c0d0f; border-top-color: {F}; color: #b4bac0; }} .foot a {{ color: {F}; }}
  .navbar a[style] {{ color: {T} !important; }} .totop {{ background: #17191c !important; color: {F} !important; border-color: #59626a !important; }}
  .mk {{ color: #2d7a2d; }} .mkbox {{ background: #f6f7f8; border-color: #17191c; }}
  @media (max-width: 820px) {{ .main > tbody > tr > td.msearch {{ background: #17191c; }} }}
"""
