from flask import Flask, render_template, request, redirect
import sqlite3
import random
import scipy.stats as stats
import math
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__)

DB_PATH = "database.db"
variants = ['A', 'B', 'C', 'D']


# -----------------------------
# Z Test Function
# -----------------------------
def z_test(conv_a, vis_a, conv_b, vis_b):

    if vis_a == 0 or vis_b == 0:
        return 0, 1

    p1 = conv_a / vis_a
    p2 = conv_b / vis_b

    p_pool = (conv_a + conv_b) / (vis_a + vis_b)

    se = math.sqrt(
        p_pool * (1 - p_pool) * ((1 / vis_a) + (1 / vis_b))
    )

    if se == 0:
        return 0, 1

    z = (p1 - p2) / se
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    return round(z, 4), round(p_value, 5)


# -----------------------------
# Required Sample Size Function ⭐
# -----------------------------
def required_sample_size(p1, p2, alpha=0.05, power=0.8):

    z_alpha = 1.96
    z_beta = 0.84

    pooled = (p1 + p2) / 2

    numerator = 2 * pooled * (1 - pooled) * (z_alpha + z_beta) ** 2
    denominator = (p2 - p1) ** 2

    if denominator == 0:
        return 0

    return math.ceil(numerator / denominator)


# -----------------------------
# Traffic Simulation Function
# -----------------------------
def simulate_traffic(results, visitors_per_variant=100):

    true_rates = {
        "A": 0.10,
        "B": 0.20,
        "C": 0.25,
        "D": 0.15
    }

    for variant in results:

        visitors = visitors_per_variant
        conversions = 0

        for _ in range(visitors):
            if random.random() < true_rates[variant]:
                conversions += 1

        results[variant]["visitors"] = visitors
        results[variant]["conversions"] = conversions

    return results


# -----------------------------
# Database Init
# -----------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS clicks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            variant TEXT,
            converted INTEGER
        )
    """)

    conn.commit()
    conn.close()


init_db()


# -----------------------------
# Index Route
# -----------------------------
@app.route("/")
def index():

    variant = random.choice(variants)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO clicks (variant, converted) VALUES (?, ?)",
        (variant, 0)
    )

    conn.commit()
    conn.close()

    return render_template("index.html", variant=variant)


# -----------------------------
# Convert Route
# -----------------------------
@app.route("/convert", methods=["POST"])
def convert():

    variant = request.form["variant"]

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
        UPDATE clicks
        SET converted = 1
        WHERE id = (
            SELECT id FROM clicks
            WHERE variant=? AND converted=0
            ORDER BY id DESC LIMIT 1
        )
    """, (variant,))

    conn.commit()
    conn.close()

    return redirect("/result")


# -----------------------------
# Result Route
# -----------------------------
@app.route("/result")
def result():

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    results = {}
    conversion_rates = {}
    data = []

    # Collect stats
    for v in variants:

        cur.execute("SELECT COUNT(*) FROM clicks WHERE variant=?", (v,))
        visitors = cur.fetchone()[0]

        cur.execute(
            "SELECT COUNT(*) FROM clicks WHERE variant=? AND converted=1",
            (v,)
        )
        conversions = cur.fetchone()[0]

        not_converted = visitors - conversions

        results[v] = {
            "visitors": visitors,
            "conversions": conversions
        }

        if visitors > 0:
            conversion_rates[v] = round((conversions / visitors) * 100, 2)
            data.append([conversions, not_converted])
        else:
            conversion_rates[v] = 0

    conn.close()

    # Chi-square test
    clean_data = [row for row in data if sum(row) > 0]

    if len(clean_data) >= 2:
        try:
            chi2, p = stats.chi2_contingency(clean_data)[:2]
        except:
            chi2, p = 0, 1
    else:
        chi2, p = 0, 1

    # Winner detection
    if p < 0.05:
        winner = max(conversion_rates, key=conversion_rates.get)
    else:
        winner = "No statistically significant winner yet"

    # Confidence Badge
    if p < 0.05:
        confidence_message = "Statistically Significant (95% Confidence)"
        confidence_color = "green"
    else:
        confidence_message = "Not Statistically Significant"
        confidence_color = "red"

    # Lift calculation
    control_variant = variants[0]
    control_rate_percent = conversion_rates.get(control_variant, 0)
    control_rate = control_rate_percent / 100

    lift = 0
    if p < 0.05 and winner != control_variant and control_rate > 0:
        lift = round(
            ((conversion_rates[winner] - control_rate_percent) / control_rate_percent) * 100,
            2
        )

    # Pairwise significance
    pairwise_results = {}

    control_vis = results[control_variant]["visitors"]
    control_conv = results[control_variant]["conversions"]

    for v in variants[1:]:

        var_vis = results[v]["visitors"]
        var_conv = results[v]["conversions"]

        z, p_val = z_test(
            control_conv,
            control_vis,
            var_conv,
            var_vis
        )

        pairwise_results[v] = {
            "z": z,
            "p": p_val,
            "significant": p_val < 0.05
        }

    # Graph Generation
    variants_list = list(conversion_rates.keys())
    rates_list = list(conversion_rates.values())

    plt.figure(figsize=(6, 4))
    plt.bar(variants_list, rates_list)
    plt.xlabel("Variants")
    plt.ylabel("Conversion Rate (%)")
    plt.title("Conversion Comparison")

    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)

    graph_url = base64.b64encode(img.getvalue()).decode()
    plt.close()

    # Dashboard calculations
    total_visitors = sum(r["visitors"] for r in results.values())
    best_variant = max(conversion_rates, key=conversion_rates.get)
    best_rate = conversion_rates[best_variant]

    # Required Sample Size Logic
    expected_rate = control_rate + 0.10
    required_n = 0

    if control_rate > 0 and expected_rate > control_rate:
        required_n = required_sample_size(control_rate, expected_rate)

    current_avg_sample = total_visitors // len(variants)

    if required_n > 0 and current_avg_sample < required_n:
        sample_message = "⚠ Data Insufficient – Need More Visitors"
    else:
        sample_message = "✅ Sample Size Looks Good"

    return render_template(
        "result.html",
        results=results,
        conversion_rates=conversion_rates,
        chi2=round(chi2, 4),
        p=round(p, 5),
        winner=winner,
        lift=lift,
        pairwise_results=pairwise_results,
        graph_url=graph_url,
        confidence_message=confidence_message,
        confidence_color=confidence_color,
        total_visitors=total_visitors,
        best_variant=best_variant,
        best_rate=best_rate,
        required_n=required_n,
        sample_message=sample_message
    )

# -----------------------------
# Reset Route
# -----------------------------
@app.route("/reset")
def reset():

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("DELETE FROM clicks")

    conn.commit()
    conn.close()

    return redirect("/")

# -----------------------------
# Simulate Traffic Route
# -----------------------------
@app.route("/simulate")
def simulate():

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    true_rates = {
        "A": 0.10,
        "B": 0.20,
        "C": 0.25,
        "D": 0.15
    }

    visitors_per_variant = 500

    for variant in variants:

        for _ in range(visitors_per_variant):

            converted = 1 if random.random() < true_rates[variant] else 0

            cur.execute(
                "INSERT INTO clicks (variant, converted) VALUES (?, ?)",
                (variant, converted)
            )

    conn.commit()
    conn.close()

    return redirect("/result")

# -----------------------------
# Run App
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
    flask
