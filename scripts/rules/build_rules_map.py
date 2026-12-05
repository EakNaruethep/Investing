#!/usr/bin/env python3
"""Build output/reports/2026-12-05-rules-eak-vs-buffett.html

Reference page only: lists Eak's rules (CLAUDE.md) next to the 20 Buffett-style
criteria (2026-12-04-buffett-mag7.html), grouped by category. Changes no rule.
"""
import html
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("output/reports/2026-12-05-rules-eak-vs-buffett.html")

# Mag7 pass count per Buffett row, from the 2026-12-04 report (NVDA META MSFT GOOGL AAPL AMZN TSLA)
PASS = {1: 3, 2: 5, 3: 5, 4: 7, 5: 6, 6: 6, 7: 7, 8: 5, 9: 3, 10: 2, 11: 6, 12: 7, 13: 5, 14: 7, 15: 1, 16: 0, 17: 0}
WHO_FAILS = {
    1: "NVDA (แกว่งเกิน ±5), AAPL, AMZN, TSLA", 2: "AMZN, TSLA", 3: "AMZN, TSLA", 4: "-", 5: "AAPL",
    6: "TSLA", 7: "-", 8: "AMZN, TSLA", 9: "MSFT, GOOGL, AMZN, TSLA", 10: "META, MSFT, GOOGL, AMZN, TSLA",
    11: "TSLA", 12: "-", 13: "AMZN, TSLA", 14: "-", 15: "ทุกตัวยกเว้น NVDA", 16: "ทุกตัว", 17: "ทุกตัว",
}
# Opinion on whether a Buffett row helps pick among the Mag7 (coordinator's notes, 2026-12-05)
USE = {
    3: ("good", "ช่วยคัดได้จริง"), 6: ("good", "ช่วยคัดได้จริง"), 8: ("good", "ช่วยคัดได้จริง"),
    9: ("good", "ช่วยคัดได้จริง"), 10: ("good", "ช่วยคัดได้จริง · น่าเอามาเสริม"),
    13: ("good", "น่าเอามาเสริม"), 15: ("good", "ตัวตัดสินจริง"),
    4: ("weak", "ผ่านทั้ง 7 ตัว ไม่ช่วยคัด"), 7: ("weak", "ผ่านทั้ง 7 ตัว ไม่ช่วยคัด"),
    12: ("weak", "ผ่านทั้ง 7 ตัว ไม่ช่วยคัด"), 14: ("weak", "ผ่านทั้ง 7 ตัว ไม่ช่วยคัด"),
    5: ("bad", "หลอกตา"), 11: ("dup", "ซ้ำกับกฎ C"),
    1: ("mid", "คัดได้บ้าง"), 2: ("mid", "ซ้อนกับ q"), 16: ("mid", "ตกทุกตัวตอนนี้"), 17: ("mid", "ตกทุกตัวตอนนี้"),
}

CATS = [
    ("price", "1. ราคาและมูลค่า", "กฎ A · Buffett ข้อ 15–17",
     "ทั้งสองชุดใช้ตัวเลขเดียวกันเป็นตัวตัดสิน คือราคาต้องไม่เกิน 70% ของมูลค่า Graham ส่วน Buffett เพิ่มด่านยืนยันอีก 1 ข้อจาก earnings yield หรือ P/FCF"),
    ("quality", "2. คุณภาพและผลตอบแทน", "กฎ B (q) · Buffett ข้อ 1–4",
     "คะแนน q ของ Eak รวม operating margin กับ ROE ไว้ในตัวเดียว ซึ่งตรงกับ Buffett ข้อ 2 และ 3 ส่วน gross margin กับ ROIC มีแต่ของ Buffett"),
    ("cash", "3. กระแสเงินสด", "กฎ B (cf) · Buffett ข้อ 8–10",
     "cf ของ Eak ดู FCF ÷ กำไรเหมือนข้อ 9 Buffett เพิ่มการดู FCF เป็นบวกเกือบทุกปี (ข้อ 8) และ capex (ข้อ 10) ซึ่งเป็นจุดที่ทำให้ MSFT, GOOGL, META, AMZN ตกช่วงลงทุน AI หนัก"),
    ("debt", "4. หนี้สิน", "กฎ B (bs) · Buffett ข้อ 5–7",
     "bs ของ Eak (หนี้สุทธิ ÷ OCF) วัดเรื่องเดียวกับข้อ 6 ข้อ 7 ผ่านทุกตัว และข้อ 5 D/E หลอกตาสำหรับบริษัทที่ซื้อหุ้นคืนมาก"),
    ("growth", "5. การเติบโตและการใช้สูตร", "กฎ C · Buffett ข้อ 11",
     "ทั้งสองชุดตัดบริษัทที่เคยขาดทุนออก แต่มองคนละด้าน กฎ C ตัดตัวที่โตเร็วเกินกว่าสูตร Graham จะใช้ได้ ส่วนข้อ 11 ต้องการให้โตอย่างน้อย 7%/ปี"),
    ("mgmt", "6. ผู้บริหารและเหตุการณ์", "กฎ D · Buffett ข้อ 12–14",
     "Buffett วัดผู้บริหารด้วยตัวเลข 3 ข้อ ส่วน Eak ใช้กฎ D ที่ห้ามซื้อเมื่อมีเหตุการณ์ที่ประเมินไม่ได้ ไม่มีข้อไหนทับกันตรง ๆ"),
    ("decide", "7. วิธีให้คะแนนและตัดสิน", "น้ำหนักคะแนน · ประตูคุณภาพ · ระดับ 1/2",
     "ทั้งสองชุดใช้ด่านบังคับ 3 ด่านเหมือนกัน คือ ผลตอบแทน หนี้ และเงินสด (ประตู q/bs/cf ของ Eak เทียบกับข้อบังคับ 3/6/8 ของ Buffett) ต่างกันที่ Eak ให้คะแนนถ่วงน้ำหนัก ส่วน Buffett นับจำนวนข้อที่ผ่าน"),
    ("port", "8. พอร์ต การซื้อขาย และการติดตาม", "ขนาดการซื้อ · IVV · การขาย · Buffett ข้อ 18–20",
     "ส่วนนี้ส่วนใหญ่เป็นของ Eak เอง เช่นการซื้อบางส่วนในระดับ 2 การพักเงินใน IVV และการถือขั้นต่ำ 3 ปี Buffett เพิ่มเรื่องจำนวนหุ้นในพอร์ต"),
]

E, B, BOTH = "eak", "buf", "both"
# (cat, src, eak_text, buffett_no, buffett_text, match, note)
RULES = [
    # 1 price
    ("price", BOTH, "<b>กฎ A ระดับ 1:</b> P/V ≤ 0.70 โดยใช้ Y = max(Aaa, 4.4%) (= ส่วนเผื่อความปลอดภัย 30%)",
     15, "ราคา ≤ 70% ของมูลค่า Graham (P/V ≤ 0.70)", "ตรงกัน: ข้อ 15",
     "เกณฑ์เดียวกันทุกตัวเลข รายงาน Buffett ใช้ V จากรายงานรายสัปดาห์ ข้อนี้คือตัวตัดสินจริงของทั้งสองชุด"),
    ("price", E, "<b>สูตรมูลค่า:</b> V = EPS × (8.5 + 2g) × 4.4 / Y, g ไม่เกิน 15%",
     None, "", "ข้อ 15 ยืมสูตรนี้ไปใช้", "Buffett ไม่มีสูตรมูลค่าของตัวเอง ในชุด 20 ข้อจึงใช้ V ของ Eak"),
    ("price", E, "<b>ตัด one-off ออกจาก EPS</b> ก่อนคำนวณ",
     None, "", "ไม่มีคู่ (แต่รายงาน Buffett ใช้วิธีเดียวกัน)", "รายงาน Buffett คิด ROE จากกำไรที่ตัด one-off แล้วเหมือนกัน แต่ไม่ได้นับเป็นข้อแยก"),
    ("price", E, "<b>กฎ A ระดับ 2:</b> P/V ≤ 0.70 โดยใช้ Aaa จริง (ไม่มีพื้น 4.4%)",
     None, "", "ไม่มีคู่", "ทำให้ซื้อได้เร็วขึ้นเมื่อดอกเบี้ยต่ำ แต่ซื้อแค่บางส่วน"),
    ("price", E, "<b>คะแนนมูลค่า (น้ำหนัก 40):</b> 10 ที่ P/V ≤ 0.70, 0 ที่ P/V ≥ 2.0, เส้นตรงระหว่างนั้น",
     None, "", "ไม่มีคู่", "Buffett ใช้ผ่าน/ไม่ผ่าน ไม่ได้ให้คะแนนต่อเนื่อง"),
    ("price", B, "", 16, "Earnings yield ≥ พันธบัตร 10 ปี + 1 จุด หรือ owner earnings yield ≥ 6%", "ไม่มีคู่ในกฎ Eak",
     "ตอนนี้ตกทั้ง 7 ตัว (พันธบัตร 10 ปี 5.08%) ใช้เป็นตัวยืนยันราคาเท่านั้น"),
    ("price", B, "", 17, "P/FCF ≤ 20 เท่า", "ไม่มีคู่ในกฎ Eak",
     "ตอนนี้ตกทั้ง 7 ตัว NVDA ใกล้สุดที่ 25 เท่า"),
    # 2 quality
    ("quality", BOTH, "<b>ประตู q ≥ 6</b> ส่วนที่ 1: operating margin ÷ 40% × 10",
     2, "Operating margin เฉลี่ย 10 ปี ≥ 15%", "ตรงกัน: ข้อ 2",
     "วัดเรื่องเดียวกัน แต่ Eak ให้เป็นคะแนนและเฉลี่ยกับ ROE ส่วน Buffett ตัดที่ 15%"),
    ("quality", BOTH, "<b>ประตู q ≥ 6</b> ส่วนที่ 2: ROE ÷ 35% × 10",
     3, "ROE ≥ 15% อย่างน้อย 8 ใน 10 ปี <span class='must'>บังคับ</span>", "ตรงกัน: ข้อ 3",
     "Buffett ดูความสม่ำเสมอ 10 ปี Eak ดูค่าปัจจุบัน"),
    ("quality", BOTH, "<b>หลักการ:</b> เลือกเฉพาะธุรกิจที่มีคุณภาพ และต้องตรวจคุณภาพธุรกิจทุกครั้ง",
     None, "ชุดคุณภาพข้อ 1–14 ทั้งชุด", "ตรงกัน: แนวคิดเดียวกัน", "เป็นหลักการตั้งต้นของทั้งสองฝั่ง"),
    ("quality", E, "<b>ธุรกิจหลักต้องแข็งแรง</b> ถ้าบริษัทลงทุนธุรกิจใหม่ (คะแนนธุรกิจหลัก น้ำหนัก 10)",
     None, "", "ไม่มีคู่", "Buffett ไม่มีข้อที่แยกธุรกิจหลักออกจากธุรกิจใหม่"),
    ("quality", B, "", 1, "Gross margin ≥ 40% และแกว่งไม่เกิน ±5 จุด ใน 10 ปี", "ไม่มีคู่ในกฎ Eak",
     "ใช้วัด moat ผ่านแค่ 3 ตัว NVDA ตกเพราะแกว่ง ไม่ใช่เพราะต่ำ"),
    ("quality", B, "", 4, "ROIC เฉลี่ย 5 ปี ≥ 12%", "ไม่มีคู่ในกฎ Eak", "ผ่านทั้ง 7 ตัว แม้แต่ TSLA จึงไม่ช่วยแยกตัวดีออกจากตัวแย่"),
    # 3 cash
    ("cash", BOTH, "<b>ประตู cf ≥ 5</b> ส่วนที่ 1: FCF ÷ กำไรสุทธิ × 10",
     9, "FCF ÷ กำไรสุทธิ ≥ 80% (รวม 5 ปี)", "ตรงกัน: ข้อ 9", "วัดเรื่องเดียวกัน ช่วยคัดได้จริง"),
    ("cash", BOTH, "<b>ต้องตรวจทุกครั้ง:</b> กระแสเงินสดย้อนหลัง",
     8, "FCF เป็นบวก ≥ 9 ใน 10 ปี <span class='must'>บังคับ</span>", "ใกล้กัน: ข้อ 8",
     "Eak สั่งให้ตรวจ ส่วน Buffett ทำเป็นเกณฑ์ที่นับได้ ช่วยคัด AMZN และ TSLA ออก"),
    ("cash", E, "<b>ประตู cf ≥ 5</b> ส่วนที่ 2: FCF margin ÷ 25% × 10",
     None, "", "ไม่มีคู่", "Buffett ไม่ได้ดู FCF เทียบรายได้"),
    ("cash", B, "", 10, "Capex ÷ กำไรสุทธิ ≤ 50% (รวม 5 ปี)", "ไม่มีคู่ในกฎ Eak",
     "ช่วยคัดได้จริงและน่าเอามาเสริม แต่ลงโทษช่วงลงทุน AI หนักของ MSFT, GOOGL, META, AMZN"),
    # 4 debt
    ("debt", BOTH, "<b>ประตู bs ≥ 5:</b> 10 ถ้าเงินสดสุทธิ ไม่งั้น 10 − 2.5 × หนี้สุทธิ ÷ OCF · และต้องตรวจหนี้ทุกครั้ง",
     6, "หนี้ ÷ กำไรสุทธิ ≤ 3 ปี <span class='must'>บังคับ</span>", "ตรงกัน: ข้อ 6",
     "วัดว่าใช้กี่ปีจึงใช้หนี้หมด ต่างกันที่ Eak ใช้ OCF ส่วน Buffett ใช้กำไรสุทธิ"),
    ("debt", B, "", 5, "D/E ≤ 0.5", "ใกล้กับ bs",
     "หลอกตา AAPL ตกเพราะซื้อหุ้นคืนจนส่วนผู้ถือหุ้นเหลือน้อย ไม่ใช่เพราะหนี้เยอะ ข้อ 6 กับ 7 วัดหนี้ได้ดีกว่า"),
    ("debt", B, "", 7, "EBIT ÷ ดอกเบี้ยจ่าย ≥ 8 เท่า", "ใกล้กับ bs", "ผ่านทั้ง 7 ตัว ไม่ช่วยคัด"),
    # 5 growth
    ("growth", BOTH, "<b>กฎ C:</b> ไม่ใช้ Graham ถ้า EPS โตเกิน 40%/ปี ทั้ง CAGR 3 ปีและ 5 ปี หรือเคยขาดทุนใน 3 ปีล่าสุด",
     11, "EPS CAGR 10 ปี ≥ 7% และไม่มีปีขาดทุน", "ใกล้กัน: ข้อ 11",
     "ทั้งคู่ตัดบริษัทที่ขาดทุน แต่มองคนละด้าน กฎ C กันโตเร็วเกิน ข้อ 11 กันโตช้าเกิน สำหรับ 7 นางฟ้าข้อ 11 จึงซ้ำกับกฎ C"),
    ("growth", E, "<b>g กำหนดรายหุ้น</b> ไม่เกิน 15%", None, "", "ไม่มีคู่", "เป็นตัวแปรในสูตร ไม่ใช่ด่านผ่าน/ไม่ผ่าน"),
    # 6 mgmt
    ("mgmt", E, "<b>กฎ D:</b> ไม่ซื้อถ้ามีเหตุการณ์ที่ประเมินไม่ได้ค้างอยู่ เช่น CEO ลาออกโดยไม่มีผู้สืบทอด",
     None, "", "ไม่มีคู่", "Buffett ชุดนี้ไม่มีข้อเชิงคุณภาพแบบนี้"),
    ("mgmt", B, "", 12, "ทดสอบ $1: มูลค่าตลาดที่เพิ่ม ÷ กำไรสะสมที่เก็บไว้ ≥ 1.0 (5 ปี)", "ไม่มีคู่ในกฎ Eak",
     "ผ่านทั้ง 7 ตัว และแกว่งตามราคาหุ้น TSLA จึงได้ 19 เท่า"),
    ("mgmt", B, "", 13, "จำนวนหุ้นเพิ่มไม่เกิน 1%/ปี (dilution, 5 ปี)", "ไม่มีคู่ในกฎ Eak",
     "น่าเอามาเสริม ช่วยคัด AMZN และ TSLA ออก"),
    ("mgmt", B, "", 14, "ผู้บริหารถือหุ้น ≥ 1% หรือ SBC ≤ 5% ของรายได้", "ไม่มีคู่ในกฎ Eak",
     "ผ่านทั้ง 7 ตัว META มี SBC 10% ของรายได้แต่ผ่านเพราะ Zuckerberg ถือหุ้นมาก"),
    # 7 decide
    ("decide", BOTH, "<b>ต้องผ่านประตูคุณภาพทั้ง 3</b> (q ≥ 6, cf ≥ 5, bs ≥ 5)",
     None, "คุณภาพต้องผ่าน ≥ 12/14 และผ่านข้อบังคับ 3, 6, 8 ทุกข้อ", "ตรงกัน: ข้อบังคับ 3/6/8",
     "คู่กันพอดี q ↔ ข้อ 3 (ROE), bs ↔ ข้อ 6 (หนี้), cf ↔ ข้อ 8 (FCF)"),
    ("decide", BOTH, "<b>ระดับ 1 (ซื้อเต็ม)</b> = ผ่านกฎ A + ผ่านประตูทั้ง 3",
     None, "ซื้อ = ผ่านด่านคุณภาพ + ด่านราคา (ข้อ 15 และอีกอย่างน้อย 1 ข้อจาก 16–17)", "ตรงกัน: โครงสร้างสองด่าน",
     "ทั้งคู่แยกด่านคุณภาพออกจากด่านราคา ต่างกันที่ Buffett ต้องผ่านด่านราคาเพิ่มอีก 1 ข้อ"),
    ("decide", E, "<b>น้ำหนักคะแนน:</b> มูลค่า 40 · คุณภาพ 20 · กระแสเงินสด 15 · หนี้ 15 · ธุรกิจหลัก 10",
     None, "", "ไม่มีคู่", "Buffett นับจำนวนข้อที่ผ่าน ทุกข้อน้ำหนักเท่ากัน"),
    ("decide", E, "<b>ระดับ 2 (ซื้อ ~1/3):</b> P/V ≤ 0.70 ด้วย Aaa จริง และคะแนนน้ำหนักเดิม (25/25/20/15/15) ≥ 7.5",
     None, "", "ไม่มีคู่", "Buffett ไม่มีการซื้อบางส่วน"),
    ("decide", E, "<b>หลักการ 70/30:</b> ลงทุนเมื่อมั่นใจว่าโอกาสชนะราว 70% แพ้ 30%",
     None, "", "ไม่มีคู่", "ตัวเลขนี้มาจาก backtest 10 ปี ที่ใช้ตั้งกฎ 2 ระดับ"),
    # 8 portfolio
    ("port", E, "<b>ไม่มีสัญญาณ</b> ให้เงินอยู่ใน IVV (S&amp;P 500)", None, "", "ไม่มีคู่",
     "รายงาน Buffett ใช้กฎนี้ต่อระหว่างรอหุ้นผ่านทั้งสองด่าน"),
    ("port", B, "", 18, "ถือหุ้น 5–10 ตัว ไม่เกิน 25% ต่อตัว", "ไม่มีคู่ในกฎ Eak", "Eak ยังไม่มีกฎจำนวนตัวหรือเพดานต่อตัว"),
    ("port", BOTH, "<b>ห้าม leverage / ห้าม margin</b> (แผนพอร์ต 9 ก.ย. 2026)", 19, "ไม่ใช้เงินกู้ในพอร์ต",
     "ตรงกัน: ข้อ 19", "กฎนี้อยู่ในแผนพอร์ตเดิม ไม่ได้อยู่ใน CLAUDE.md"),
    ("port", BOTH, "<b>ขายเมื่อ</b> ไม่ผ่านประตูคุณภาพ 2 ไตรมาสติด",
     20, "ขายเมื่อตกข้อ 1–14 อย่างน้อย 2 ข้อ ติดกัน 2 ปี", "ใกล้กัน: ข้อ 20",
     "Eak ตอบสนองเร็วกว่า (ดูรายไตรมาส) Buffett รอ 2 ปีและทบทวนปีละครั้ง"),
    ("port", E, "<b>ไม่ขายเพราะแพงอย่างเดียว</b> และถือขั้นต่ำ 3 ปี (ลงทุนระยะยาว)", None, "", "ไม่มีคู่",
     "สอดคล้องกับแนวคิด Buffett แต่ชุด 20 ข้อไม่ได้เขียนไว้"),
    ("port", E, "<b>ขายเพื่อเปลี่ยนตัว</b> เมื่อมีโอกาสระดับ 1 ที่ดีกว่าชัดเจน", None, "", "ไม่มีคู่", ""),
    ("port", E, "<b>การติดตาม:</b> ตั้ง price alert ที่ 0.7V · คำนวณใหม่หลังงบไตรมาส · ดู Aaa บน FRED ทุกเดือน",
     None, "", "ไม่มีคู่", "รายงานรายวันและรายสัปดาห์ทำส่วนนี้ให้อัตโนมัติ"),
]

SRC_LABEL = {BOTH: "ตรงกัน", E: "Eak อย่างเดียว", B: "Buffett อย่างเดียว"}
SRC_CLS = {BOTH: "s-both", E: "s-eak", B: "s-buf"}
USE_CLS = {"good": "b-good", "weak": "b-muted", "bad": "b-bad", "dup": "b-warn", "mid": "b-muted"}


def esc(s):
    return html.escape(s, quote=True)


def counts(cat=None):
    rs = [r for r in RULES if cat is None or r[0] == cat]
    return {k: sum(1 for r in rs if r[1] == k) for k in (BOTH, E, B)}


def buf_cell(r):
    no, txt = r[3], r[4]
    if not txt:
        return "<span class='muted'>–</span>"
    head = f"<b>ข้อ {no}.</b> " if no else ""
    extra = ""
    if no in PASS:
        lvl, lab = USE[no]
        extra = (f"<div class='mini'><span class='badge {USE_CLS[lvl]}'>{lab}</span> "
                 f"<span class='muted'>7 นางฟ้าผ่าน {PASS[no]}/7</span></div>")
    return head + txt + extra


def rule_table(rows, show_cat=False):
    h = ["<div class='tblwrap'><table class='rules'><tr>"]
    if show_cat:
        h.append("<th>หมวด</th>")
    h.append("<th>ที่มา</th><th>กฎของ Eak</th><th>เกณฑ์ Buffett</th><th>จับคู่</th><th>หมายเหตุ</th></tr>")
    catname = {c[0]: c[1] for c in CATS}
    for r in rows:
        cat, src, eak, no, buf, match, note = r
        h.append(f"<tr class='{SRC_CLS[src]}-row'>")
        if show_cat:
            h.append(f"<td class='nowrap'>{esc(catname[cat])}</td>")
        h.append(f"<td class='nowrap'><span class='src {SRC_CLS[src]}'>{SRC_LABEL[src]}</span></td>")
        h.append(f"<td>{eak or '<span class=muted>–</span>'}</td><td>{buf_cell(r)}</td>")
        h.append(f"<td class='match'>{esc(match)}</td><td class='note'>{esc(note)}</td></tr>")
    h.append("</table></div>")
    return "".join(h)


def stacked_chart():
    # horizontal stacked bars: rules per category by source
    W, rowh, left, right = 760, 30, 230, 60
    maxn = max(sum(counts(c[0]).values()) for c in CATS)
    sc = (W - left - right) / maxn
    H = rowh * len(CATS) + 40
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='จำนวนกฎในแต่ละหมวด แยกตามที่มา'>"]
    for i in range(maxn + 1):
        x = left + i * sc
        out.append(f"<line x1='{x:.1f}' y1='8' x2='{x:.1f}' y2='{H-26}' stroke='#24272e'/>"
                   f"<text x='{x:.1f}' y='{H-10}' fill='#7b7f8c' font-size='11' text-anchor='middle'>{i}</text>")
    for j, (cid, name, *_r) in enumerate(CATS):
        y = 12 + j * rowh
        c = counts(cid)
        out.append(f"<text x='{left-10}' y='{y+15}' fill='#d8d9e3' font-size='12.5' text-anchor='end'>{esc(name)}</text>")
        x = left
        for k, col in ((BOTH, "#73bf69"), (E, "#5794f2"), (B, "#ff9830")):
            if c[k]:
                w = c[k] * sc
                out.append(f"<rect x='{x+1:.1f}' y='{y}' width='{w-2:.1f}' height='20' rx='2' fill='{col}'>"
                           f"<title>{esc(name)} · {SRC_LABEL[k]} {c[k]} ข้อ</title></rect>"
                           f"<text x='{x+w/2:.1f}' y='{y+14.5}' fill='#111217' font-size='11.5' font-weight='600' text-anchor='middle'>{c[k]}</text>")
                x += w
        out.append(f"<text x='{x+8:.1f}' y='{y+14.5}' fill='#a4a7b3' font-size='11.5'>{sum(c.values())}</text>")
    out.append("</svg>")
    return "".join(out)


def pass_chart():
    # Buffett rows 1-17: how many of the Mag7 pass
    W, left, right, rowh = 760, 250, 150, 22
    sc = (W - left - right) / 7
    H = rowh * 17 + 36
    names = {1: "Gross margin", 2: "Operating margin", 3: "ROE", 4: "ROIC", 5: "D/E", 6: "หนี้ ÷ กำไร",
             7: "EBIT ÷ ดอกเบี้ย", 8: "FCF เป็นบวก", 9: "FCF ÷ กำไร", 10: "Capex ÷ กำไร", 11: "EPS CAGR",
             12: "ทดสอบ $1", 13: "Dilution", 14: "Insider / SBC", 15: "P/V ≤ 0.70", 16: "Earnings yield", 17: "P/FCF"}
    col = {"good": "#73bf69", "weak": "#5a5f6b", "bad": "#ff7383", "dup": "#fade2a", "mid": "#8ab8ff"}
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='จำนวน 7 นางฟ้าที่ผ่านเกณฑ์ Buffett แต่ละข้อ'>"]
    for i in range(8):
        x = left + i * sc
        out.append(f"<line x1='{x:.1f}' y1='4' x2='{x:.1f}' y2='{H-24}' stroke='#24272e'/>"
                   f"<text x='{x:.1f}' y='{H-8}' fill='#7b7f8c' font-size='11' text-anchor='middle'>{i}</text>")
    for n in range(1, 18):
        y = 6 + (n - 1) * rowh
        lvl, lab = USE[n]
        out.append(f"<text x='{left-10}' y='{y+12}' fill='#d8d9e3' font-size='12' text-anchor='end'>{n}. {esc(names[n])}</text>")
        w = max(PASS[n] * sc, 2)
        out.append(f"<rect x='{left}' y='{y+1}' width='{w:.1f}' height='14' rx='2' fill='{col[lvl]}'>"
                   f"<title>ข้อ {n} {esc(names[n])}: ผ่าน {PASS[n]}/7 · ตกคือ {esc(WHO_FAILS[n])}</title></rect>")
        out.append(f"<text x='{left+w+6:.1f}' y='{y+12}' fill='#a4a7b3' font-size='11.5'>{PASS[n]}/7 · {esc(lab)}</text>")
    out.append("</svg>")
    return "".join(out)


def page():
    tot = counts()
    n = len(RULES)
    tabs = [("summary", "สรุป")] + [(c[0], c[1]) for c in CATS] + [("all", "ตารางรวมทุกข้อ")]
    nav = "".join(f"<button class='tab-btn' data-tab='{t}'>{esc(lab)}</button>" for t, lab in tabs)

    # overview table
    ov = ["<div class='tblwrap'><table class='ov'><tr><th>หมวด</th><th>ครอบคลุม</th><th>ตรงกัน</th><th>Eak อย่างเดียว</th><th>Buffett อย่างเดียว</th><th>สรุปสั้น</th></tr>"]
    for cid, name, cover, summ in CATS:
        c = counts(cid)
        ov.append(f"<tr><td class='nowrap'><a href='#{cid}' class='jump' data-tab='{cid}'>{esc(name)}</a></td>"
                  f"<td class='nowrap muted'>{esc(cover)}</td><td>{c[BOTH]}</td><td>{c[E]}</td><td>{c[B]}</td>"
                  f"<td class='note'>{esc(summ)}</td></tr>")
    ov.append(f"<tr class='tot'><td><b>รวม</b></td><td></td><td><b>{tot[BOTH]}</b></td><td><b>{tot[E]}</b></td><td><b>{tot[B]}</b></td><td></td></tr></table></div>")

    summary = f"""
<section class='tab' id='tab-summary'>
<h2>สรุป</h2>
<div class='grid4'>
<div class='tile'><div class='muted'>กฎทั้งหมดในหน้านี้</div><div class='big'>{n}</div><div class='sub'>กฎของ Eak + เกณฑ์ Buffett 20 ข้อ</div></div>
<div class='tile'><div class='muted'>ตรงกันหรือใกล้กัน</div><div class='big' style='color:var(--s1)'>{tot[BOTH]}</div><div class='sub'>วัดเรื่องเดียวกันทั้งสองชุด</div></div>
<div class='tile'><div class='muted'>มีแต่ของ Eak</div><div class='big' style='color:var(--s3)'>{tot[E]}</div><div class='sub'>ระดับ 1/2, IVV, กฎ D, ธุรกิจหลัก ฯลฯ</div></div>
<div class='tile'><div class='muted'>มีแต่ของ Buffett</div><div class='big' style='color:var(--s2)'>{tot[B]}</div><div class='sub'>gross margin, ROIC, capex, dilution ฯลฯ</div></div>
</div>
<div class='card'>
<h3>ประเด็นหลัก</h3>
<ul>
<li><b>แกนกลางเหมือนกัน</b> ทั้งสองชุดใช้ราคาซื้อเดียวกัน (P/V ≤ 0.70 ตามสูตร Graham) และมีด่านบังคับ 3 ด่านที่คู่กันพอดี: q ↔ ข้อ 3 (ROE), bs ↔ ข้อ 6 (หนี้), cf ↔ ข้อ 8 (FCF)</li>
<li><b>ต่างกันที่วิธีตัดสิน</b> Eak ให้คะแนนถ่วงน้ำหนัก (มูลค่า 40) และมีซื้อบางส่วนในระดับ 2 ส่วน Buffett นับจำนวนข้อที่ผ่าน (≥ 12/14) และต้องผ่านด่านราคาเพิ่มอีก 1 ข้อ</li>
<li><b>ของ Buffett ที่น่าเอามาเสริม:</b> ข้อ 10 capex และข้อ 13 dilution เพราะคัด 7 นางฟ้าได้จริงและกฎของ Eak ยังไม่มี</li>
<li><b>ของ Buffett ที่แทบไม่ช่วยกับ 7 นางฟ้า:</b> ข้อ 4, 7, 12, 14 ผ่านทั้ง 7 ตัว ข้อ 5 D/E หลอกตา (AAPL ตกเพราะซื้อหุ้นคืน) ข้อ 11 ซ้ำกับกฎ C</li>
<li><b>ของ Eak ที่ Buffett ไม่มี:</b> กฎ D (เหตุการณ์ที่ประเมินไม่ได้), ธุรกิจหลักต้องแข็งแรง, ซื้อ ~1/3 ในระดับ 2, พักเงินใน IVV, ถือขั้นต่ำ 3 ปีและไม่ขายเพราะแพงอย่างเดียว</li>
</ul>
<p class='muted'>หน้านี้เป็นเอกสารอ้างอิงเท่านั้น ไม่ได้เปลี่ยนกฎใดใน CLAUDE.md</p>
</div>
<h2>ภาพรวมแต่ละหมวด</h2>
<div class='grid2'>
<div class='card'><h3>จำนวนกฎในแต่ละหมวด แยกตามที่มา</h3>
<div class='legend'><span><i style='background:#73bf69'></i>ตรงกัน</span><span><i style='background:#5794f2'></i>Eak อย่างเดียว</span><span><i style='background:#ff9830'></i>Buffett อย่างเดียว</span></div>
{stacked_chart()}</div>
<div class='card'><h3>เกณฑ์ Buffett ข้อ 1–17 ช่วยคัด 7 นางฟ้าได้แค่ไหน</h3>
<div class='legend'><span><i style='background:#73bf69'></i>ช่วยคัดได้จริง</span><span><i style='background:#8ab8ff'></i>คัดได้บ้าง / ตกทุกตัวตอนนี้</span><span><i style='background:#5a5f6b'></i>ผ่านทุกตัว ไม่ช่วยคัด</span><span><i style='background:#ff7383'></i>หลอกตา</span><span><i style='background:#fade2a'></i>ซ้ำกับกฎ C</span></div>
{pass_chart()}
<p class='muted'>จำนวนตัวที่ผ่านมาจากรายงาน 4 ธ.ค. 2026 (ราคาปิด 3 ธ.ค.) ข้อที่ผ่าน 7/7 ไม่ได้แยกตัวดีออกจากตัวแย่ ข้อ 18–20 เป็นกฎของพอร์ต ไม่ได้วัดรายตัว</p></div>
</div>
<div class='card'>{''.join(ov)}</div>
</section>"""

    secs = [summary]
    for cid, name, cover, summ in CATS:
        rows = [r for r in RULES if r[0] == cid]
        c = counts(cid)
        secs.append(f"""
<section class='tab' id='tab-{cid}'>
<h2>{esc(name)}</h2>
<div class='card'><p class='muted'>{esc(cover)} · ตรงกัน {c[BOTH]} · Eak อย่างเดียว {c[E]} · Buffett อย่างเดียว {c[B]}</p>
<p>{esc(summ)}</p></div>
<div class='card'>{rule_table(rows)}</div>
</section>""")
    order = {c[0]: i for i, c in enumerate(CATS)}
    allrows = sorted(RULES, key=lambda r: order[r[0]])
    secs.append(f"""
<section class='tab' id='tab-all'>
<h2>ตารางรวมทุกข้อ</h2>
<div class='card'><div class='filters'><span class='muted'>กรองตามที่มา:</span>
<button class='flt on' data-f='all'>ทั้งหมด ({n})</button>
<button class='flt' data-f='s-both'>ตรงกัน ({tot[BOTH]})</button>
<button class='flt' data-f='s-eak'>Eak อย่างเดียว ({tot[E]})</button>
<button class='flt' data-f='s-buf'>Buffett อย่างเดียว ({tot[B]})</button></div>
{rule_table(allrows, show_cat=True)}</div>
</section>""")

    return f"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>รวมกฎของ Eak กับเกณฑ์ Buffett</title>
<style>
:root{{color-scheme:dark;--bg:#111217;--surface-1:#181b1f;--surface-2:#22252b;--border:#2c3037;--grid:#24272e;--text-primary:#d8d9e3;--text-secondary:#a4a7b3;--text-muted:#7b7f8c;
--s1:#73bf69;--s2:#ff9830;--s3:#5794f2;--good:#73bf69;--good-bg:#1b2e1d;--warn:#fade2a;--warn-bg:#332f12;--bad:#ff7383;--bad-bg:#3a1a20;--brand:linear-gradient(90deg,#f05a28,#fbca0a)}}
*{{box-sizing:border-box}}html{{background:var(--bg)}}
body{{margin:0;background:var(--bg);color:var(--text-primary);font-family:Inter,"IBM Plex Sans Thai","Leelawadee UI",system-ui,sans-serif;line-height:1.55;font-size:14px}}
body::before{{content:"";display:block;height:3px;background:var(--brand)}}
.wrap{{max-width:1440px;margin:0 auto;padding:16px 16px 64px}}a{{color:#6e9fff}}
h1{{font-size:20px;font-weight:500;line-height:1.3;margin:0 0 6px;padding:12px 14px;background:var(--surface-1);border:1px solid var(--border);border-radius:4px}}
h1::before{{content:"▦  Dashboards / Investing / ";display:block;font-size:12px;font-weight:400;color:var(--text-muted);margin-bottom:2px}}
h2{{font-size:15px;font-weight:500;margin:22px 0 6px;padding:6px 2px;border-bottom:1px solid var(--border)}}
h2::before{{content:"⌄";display:inline-block;color:var(--text-muted);margin-right:8px;transform:translateY(-3px)}}
h3{{font-size:13.5px;font-weight:500;margin:0 0 8px}}.card>h3:first-child{{margin:-14px -14px 10px;padding:7px 14px;border-bottom:1px solid var(--grid)}}
p{{margin:6px 0}}.sub{{color:var(--text-secondary)}}.muted{{color:var(--text-muted);font-size:12.5px}}
.card{{background:var(--surface-1);border:1px solid var(--border);border-radius:4px;padding:14px;margin-top:10px}}
.grid4{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:8px}}.grid2 .card{{margin-top:0;min-width:0}}
.tile{{background:var(--surface-1);border:1px solid var(--border);border-radius:4px;padding:10px 12px}}.tile .big{{font-size:28px;font-weight:500;line-height:1.3;margin:4px 0}}
.tblwrap{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
table{{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--grid);text-align:left;vertical-align:top}}
th{{color:#6e9fff;font-weight:500;font-size:12px;background:var(--surface-1);border-bottom:1px solid var(--border);white-space:nowrap}}
tr:hover td{{background:rgba(204,204,220,.05)}}
table.ov td:nth-child(n+3):nth-child(-n+5),table.ov th:nth-child(n+3):nth-child(-n+5){{text-align:right}}
table.rules td{{min-width:150px}}table.rules td.nowrap{{min-width:0}}
.nowrap{{white-space:nowrap}}.match{{color:var(--text-secondary);font-size:12.5px;min-width:130px!important}}.note{{color:var(--text-secondary);font-size:12.5px;min-width:220px}}
tr.tot td{{border-top:1px solid var(--border)}}
.badge{{display:inline-block;padding:1px 7px;border-radius:2px;font-size:11.5px;font-weight:500;white-space:nowrap}}
.b-good{{background:var(--good-bg);color:var(--good)}}.b-warn{{background:var(--warn-bg);color:var(--warn)}}.b-bad{{background:var(--bad-bg);color:var(--bad)}}.b-muted{{background:var(--surface-2);color:var(--text-secondary)}}
.src{{display:inline-block;padding:1px 8px;border-radius:2px;font-size:12px;font-weight:500;white-space:nowrap;border:1px solid}}
.s-both{{color:#73bf69;border-color:rgba(115,191,105,.5);background:rgba(115,191,105,.1)}}
.s-eak{{color:#8ab8ff;border-color:rgba(87,148,242,.5);background:rgba(87,148,242,.1)}}
.s-buf{{color:#ffb357;border-color:rgba(255,152,48,.5);background:rgba(255,152,48,.1)}}
tr.s-both-row td:first-child{{box-shadow:inset 3px 0 #73bf69}}tr.s-eak-row td:first-child{{box-shadow:inset 3px 0 #5794f2}}tr.s-buf-row td:first-child{{box-shadow:inset 3px 0 #ff9830}}
.mini{{margin-top:4px}}
.must{{font-size:10.5px;color:var(--warn);border:1px solid rgba(250,222,42,.4);border-radius:2px;padding:0 4px;margin-left:4px;white-space:nowrap}}
.legend{{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--text-secondary);margin:6px 0 8px}}.legend i{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
svg{{display:block;width:100%;height:auto}}svg text{{font-family:inherit}}
ul{{margin:6px 0;padding-left:20px}}li{{margin:4px 0}}
.tabs{{display:flex;flex-wrap:wrap;gap:4px;margin:12px 0 0;border-bottom:1px solid var(--border);position:sticky;top:0;background:var(--bg);z-index:5;padding-top:6px}}
.tab-btn,.flt{{font:inherit;font-size:13px;color:var(--text-secondary);background:transparent;border:1px solid transparent;border-bottom:none;border-radius:4px 4px 0 0;padding:7px 12px;cursor:pointer}}
.tab-btn:hover,.flt:hover{{color:var(--text-primary)}}
.tab-btn.on{{color:var(--text-primary);background:var(--surface-1);border-color:var(--border);box-shadow:inset 0 2px #f05a28;margin-bottom:-1px}}
.filters{{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:8px}}
.flt{{border:1px solid var(--border);border-radius:2px;padding:3px 10px;font-size:12.5px}}.flt.on{{color:var(--text-primary);background:var(--surface-2)}}
.js .tab{{display:none}}.js .tab.on{{display:block}}
@media (max-width:700px){{.tabs{{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch}}.tab-btn{{white-space:nowrap;flex:0 0 auto}}}}
@media print{{.tabs,.filters{{display:none}}.js .tab{{display:block}}}}
</style></head>
<body><div class="wrap">
<h1>รวมกฎของ Eak กับเกณฑ์ Buffett 20 ข้อ</h1>
<p class="sub">จัดทำ 5 ธ.ค. 2026 · กฎของ Eak จาก CLAUDE.md (กฎ 2 ระดับ ตกลงใช้ 18 พ.ย. 2026) · เกณฑ์ Buffett และผล 7 นางฟ้าจากรายงาน <a href="2026-12-04-buffett-mag7.html">4 ธ.ค. 2026</a></p>
<p class="muted">แต่ละข้อติดป้ายว่ามาจาก <span class="src s-both">ตรงกัน</span> <span class="src s-eak">Eak อย่างเดียว</span> หรือ <span class="src s-buf">Buffett อย่างเดียว</span> และบอกว่าจับคู่กับข้อไหน</p>
<nav class="tabs">{nav}</nav>
{''.join(secs)}
</div>
<script>
(function(){{
  document.documentElement.classList.add('js');document.body.classList.add('js');
  var btns=[].slice.call(document.querySelectorAll('.tab-btn'));
  function show(id){{
    if(!document.getElementById('tab-'+id))id='summary';
    [].forEach.call(document.querySelectorAll('.tab'),function(s){{s.classList.toggle('on',s.id==='tab-'+id)}});
    btns.forEach(function(b){{b.classList.toggle('on',b.dataset.tab===id)}});
  }}
  btns.forEach(function(b){{b.addEventListener('click',function(){{history.replaceState(null,'','#'+b.dataset.tab);show(b.dataset.tab);window.scrollTo(0,0)}})}});
  [].forEach.call(document.querySelectorAll('.jump'),function(a){{a.addEventListener('click',function(e){{e.preventDefault();history.replaceState(null,'','#'+a.dataset.tab);show(a.dataset.tab);window.scrollTo(0,0)}})}});
  var flts=[].slice.call(document.querySelectorAll('.flt'));
  flts.forEach(function(f){{f.addEventListener('click',function(){{
    flts.forEach(function(x){{x.classList.toggle('on',x===f)}});
    [].forEach.call(document.querySelectorAll('#tab-all tr[class]'),function(tr){{
      tr.style.display=(f.dataset.f==='all'||tr.className.indexOf(f.dataset.f+'-row')===0)?'':'none'}});
  }})}});
  show((location.hash||'#summary').slice(1));
}})();
</script>
</body></html>"""


OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page(), encoding="utf-8")
print(OUT, len(RULES), counts())
