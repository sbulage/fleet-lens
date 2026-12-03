"""Applies the saved theme before the page paints (loaded in <head>, so there is no flash)."""

THEME_JS = r"""(function(){try{var d=document.documentElement,t=localStorage.getItem('theme'),c=localStorage.getItem('code-theme');
if(t&&/^[a-z]{3,12}$/.test(t))d.setAttribute('data-theme',t);
if(c&&/^[a-z]{3,12}$/.test(c))d.setAttribute('data-code',c);}catch(e){}})();"""

THEMES = (("auto", "Auto (system)"), ("light", "Light"), ("dark", "Dark"), ("midnight", "Midnight"),
          ("nord", "Nord"), ("solarized", "Solarized light"), ("contrast", "High contrast"))

# YAML code-block themes: independent of the page theme. keys: code bg, text, gutter, then token colours.
CODE_THEMES = (
    ("tokyo", "Tokyo Night", dict(code="#0f1424", codetext="#e6e9f5", codeline="#4b5578", key="#7aa2f7", str="#9ece6a", num="#ff9e64",
                                  kw="#bb9af7", cm="#7f89b0", dash="#f7768e", p="#9aa5ce", val="#e6e9f5")),
    ("dracula", "Dracula", dict(code="#282a36", codetext="#f8f8f2", codeline="#6272a4", key="#8be9fd", str="#f1fa8c", num="#bd93f9",
                                kw="#ff79c6", cm="#7b88b8", dash="#ff79c6", p="#f8f8f2", val="#f8f8f2")),
    ("monokai", "Monokai", dict(code="#272822", codetext="#f8f8f2", codeline="#75715e", key="#a6e22e", str="#e6db74", num="#ae81ff",
                                kw="#f92672", cm="#9a9680", dash="#f92672", p="#f8f8f2", val="#f8f8f2")),
    ("onedark", "One Dark", dict(code="#282c34", codetext="#abb2bf", codeline="#4b5263", key="#e06c75", str="#98c379", num="#d19a66",
                                 kw="#c678dd", cm="#7f8796", dash="#56b6c2", p="#abb2bf", val="#abb2bf")),
    ("github", "GitHub light", dict(code="#ffffff", codetext="#24292f", codeline="#8c959f", key="#116329", str="#0a3069", num="#0550ae",
                                    kw="#cf222e", cm="#6e7781", dash="#cf222e", p="#24292f", val="#24292f")),
    ("solardark", "Solarized dark", dict(code="#002b36", codetext="#93a1a1", codeline="#586e75", key="#268bd2", str="#2aa198", num="#cb4b16",
                                         kw="#6c71c4", cm="#657b83", dash="#dc322f", p="#839496", val="#93a1a1")),
    ("nord", "Nord", dict(code="#2e3440", codetext="#d8dee9", codeline="#616e88", key="#81a1c1", str="#a3be8c", num="#d08770",
                          kw="#b48ead", cm="#7b88a1", dash="#bf616a", p="#9aa5b8", val="#d8dee9")),
    ("contrast", "High contrast", dict(code="#000000", codetext="#ffffff", codeline="#9a9a9a", key="#6cb6ff", str="#7ee787", num="#ffa657",
                                       kw="#d2a8ff", cm="#b8b8b8", dash="#ff7b72", p="#e0e0e0", val="#ffffff")),
)


def code_theme_css():
    out = []
    for name, _label, d in CODE_THEMES:
        vars_ = ";".join("--%s:%s" % (("tk-" + k) if k in ("key", "str", "num", "kw", "cm", "dash", "p", "val") else k, v)
                         for k, v in d.items())
        # html:root[...] outranks the auto dark-mode rule (:root:not([data-theme])), which would otherwise win
        out.append("html:root[data-code=%s]{%s}" % (name, vars_))
    return "\n".join(out)
