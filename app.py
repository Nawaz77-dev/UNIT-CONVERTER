# app.py
"""
Gradio Unit Converter (MKS / FPS / SI)
Drop this file into a Hugging Face Space (Gradio runtime) as app.py.
For quick testing in Colab, run demo.launch(share=True).
"""

import gradio as gr
import pandas as pd

# -----------------------------
# Unit tables: factor = multiply unit -> SI value
# (SI base units used as pivot: meter, kilogram, second, newton, joule, etc.)
# -----------------------------
LENGTH = {
    "m": 1.0, "km": 1000.0, "cm": 0.01, "mm": 0.001,
    "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344
}

MASS = {
    "kg": 1.0, "g": 0.001, "lbm": 0.45359237, "slug": 14.593902937206724
}

FORCE = {
    "N": 1.0, "lbf": 4.4482216152605, "kgf": 9.80665
}

PRESSURE = {
    "Pa": 1.0, "kPa": 1000.0, "bar": 100000.0, "psi": 6894.757293168, "atm": 101325.0
}

ENERGY = {
    "J": 1.0, "kJ": 1000.0, "cal": 4.184, "kcal": 4184.0,
    "BTU": 1055.05585262, "ft·lbf": 1.3558179483314004
}

POWER = {"W": 1.0, "kW": 1000.0, "hp": 745.699872}

VOLUME = {"m^3": 1.0, "L": 0.001, "mL": 1e-6, "ft^3": 0.028316846592, "gal(US)": 0.003785411784}

AREA = {"m^2": 1.0, "cm^2": 1e-4, "ft^2": 0.09290304, "in^2": 0.00064516, "acre": 4046.8564224}

SPEED = {"m/s": 1.0, "km/h": 1000.0/3600.0, "ft/s": 0.3048, "mph": 0.44704}

TIME = {"s": 1.0, "min": 60.0, "h": 3600.0, "day": 86400.0}

TEMP_UNITS = ["C", "F", "K"]

CATEGORIES = {
    "Length": LENGTH,
    "Mass": MASS,
    "Force": FORCE,
    "Pressure": PRESSURE,
    "Energy": ENERGY,
    "Power": POWER,
    "Volume": VOLUME,
    "Area": AREA,
    "Speed": SPEED,
    "Time": TIME,
    "Temperature": None
}

# -----------------------------
# Conversion helpers
# -----------------------------
def convert_linear(value, frm, to, table):
    """Convert linear/derived units via SI pivot."""
    si_val = float(value) * table[frm]   # to SI
    return si_val / table[to]            # SI -> target

def convert_temperature(v, frm, to):
    v = float(v)
    # convert incoming to Celsius
    if frm == "C":
        c = v
    elif frm == "F":
        c = (v - 32.0) * 5.0/9.0
    elif frm == "K":
        c = v - 273.15
    else:
        raise ValueError("Unknown temperature unit")
    # c -> target
    if to == "C":
        return c
    elif to == "F":
        return c * 9.0/5.0 + 32.0
    elif to == "K":
        return c + 273.15

# -----------------------------
# Gradio functions (UI logic)
# -----------------------------
def update_unit_choices(category):
    """Return updates for From and To dropdowns when category changes."""
    if category == "Temperature":
        units = TEMP_UNITS
    else:
        units = sorted(list(CATEGORIES[category].keys()))
    # default from = first, to = second (if exists)
    from_update = gr.update(choices=units, value=units[0])
    to_update = gr.update(choices=units, value=units[1] if len(units) > 1 else units[0])
    return from_update, to_update

def do_convert(category, value, frm, to, history):
    """
    Performs conversion and updates history.
    Returns: (result_text, new_history_list, history_dataframe)
    """
    try:
        if category == "Temperature":
            res = convert_temperature(value, frm, to)
        else:
            table = CATEGORIES[category]
            res = convert_linear(value, frm, to, table)
        result_text = f"{value} {frm} = {res:.8g} {to}"
        # update history (most recent first)
        entry = {"category": category, "input": float(value), "from": frm, "result": float(res), "to": to}
        if history is None:
            history = []
        new_history = [entry] + history
        df = pd.DataFrame(new_history)
        return result_text, new_history, df
    except Exception as e:
        # return error message, keep existing history
        return f"Error: {e}", history or [], pd.DataFrame(history or [])

def clear_history(history):
    """Clear stored history."""
    return "History cleared.", [], pd.DataFrame([], columns=["category", "input", "from", "result", "to"])

# -----------------------------
# Build Gradio UI
# -----------------------------
with gr.Blocks() as demo:
    gr.Markdown("## 🌐 Unit Converter — MKS / FPS / SI friendly")
    gr.Markdown("**How it works:** conversions go via SI (meter, kilogram, second, newton, joule). You can convert units from different systems (FPS, MKS, SI).")

    with gr.Row():
        category = gr.Dropdown(list(CATEGORIES.keys()), value="Length", label="Category", interactive=True)
        from_unit = gr.Dropdown(choices=sorted(list(LENGTH.keys())), value="m", label="From unit")
        to_unit = gr.Dropdown(choices=sorted(list(LENGTH.keys())), value="km", label="To unit")

    value = gr.Number(value=1.0, label="Value to convert")
    result = gr.Textbox(label="Result", interactive=False)
    history_df = gr.Dataframe(headers=["category", "input", "from", "result", "to"], label="History (most recent first)", interactive=False)

    convert_btn = gr.Button("Convert")
    clear_btn = gr.Button("Clear history")

    # internal state to keep history
    history_state = gr.State([])

    # events
    category.change(fn=update_unit_choices, inputs=category, outputs=[from_unit, to_unit])
    convert_btn.click(fn=do_convert, inputs=[category, value, from_unit, to_unit, history_state],
                      outputs=[result, history_state, history_df])
    clear_btn.click(fn=clear_history, inputs=[history_state], outputs=[result, history_state, history_df])

    gr.Markdown("**Notes:**\n- FPS units included: `ft`, `in`, `lbm` (pound-mass), `lbf` (pound-force), `slug`, `psi`, `ft·lbf`, `hp`.\n- MKS/SI units: `m`, `kg`, `N`, `Pa`, `J`, `W`, etc.")

# For local testing you can run `python app.py`. 
# In Colab, replace the last line with: demo.launch(share=True)
if __name__ == "__main__":
    demo.launch()  # for Colab testing change to demo.launch(share=True)
