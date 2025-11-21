from fpdf import FPDF

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'CNC-001 Operation & Maintenance Manual', 0, 1, 'C')

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, title, 0, 1, 'L')
        self.ln(4)

    def chapter_body(self, body):
        self.set_font('Arial', '', 12)
        self.multi_cell(0, 10, body)
        self.ln()

pdf = PDF()
pdf.add_page()

pdf.chapter_title('1. Troubleshooting Overheating')
pdf.chapter_body(
    'If the machine temperature exceeds 50 degrees Celsius, check the coolant filter. '
    'A clogged filter (Part #CF-202) is the most common cause. '
    'Ensure the coolant flow rate is above 1200 mm/min. '
    'If the temperature exceeds 60 degrees, perform an emergency stop immediately.'
)

pdf.chapter_title('2. Spindle Maintenance')
pdf.chapter_body(
    'The spindle should operate between 4000 and 6000 RPM for optimal tool life. '
    'Vibration at high speeds indicates worn bearings. '
    'Lubricate the spindle every 40 hours of operation using Grade A Grease.'
)

pdf.output('backend/manual.pdf', 'F')
print("Created backend/manual.pdf")
