from fpdf import FPDF


def sanitize_text(text):
    replacements = {
        "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-",
        "\u2026": "...",
        "\u2022": "-",
        "\u00a0": " ",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    # Final safety net: strip anything else the font still can't render
    return text.encode("latin-1", errors="ignore").decode("latin-1")


def build_resume_pdf(output_path, candidate_name, contact_line, sections):
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, sanitize_text(candidate_name), ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, sanitize_text(contact_line), ln=True)
    pdf.ln(4)

    for heading, body_lines in sections:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, sanitize_text(heading), ln=True)
        y = pdf.get_y()
        pdf.set_draw_color(180, 180, 180)
        pdf.line(10, y, 200, y)
        pdf.ln(2)

        pdf.set_font("Helvetica", "", 10)
        for line in body_lines:
            line = sanitize_text(line.strip())
            if not line:
                continue
            if line.startswith(("-", "*")):
                text = line.lstrip("-* ").strip()
                pdf.cell(5)
                pdf.multi_cell(0, 5.5, f"- {text}")
            else:
                pdf.multi_cell(0, 5.5, line)
        pdf.ln(3)

    pdf.output(str(output_path))