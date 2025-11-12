import sqlite3
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

DB_PATH = "finance.db"

# --- Buat tabel jika belum ada ---
def setup_database():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        type TEXT,
        amount REAL,
        category TEXT,
        note TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()
    conn.close()

# --- Tambah transaksi ---
async def add_transaction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        data = update.message.text.split()
        if len(data) < 3:
            await update.message.reply_text("Format salah. Contoh:\n/tambah pemasukan 50000 gaji")
            return
        t_type = data[1]
        amount = float(data[2])
        note = " ".join(data[3:]) if len(data) > 3 else "-"
        user_id = update.effective_user.id

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("""
        INSERT INTO transactions (user_id, type, amount, note)
        VALUES (?, ?, ?, ?)
        """, (user_id, t_type, amount, note))
        conn.commit()
        conn.close()

        await update.message.reply_text(f"✅ Transaksi {t_type} sebesar {amount} berhasil ditambahkan.")
    except Exception as e:
        await update.message.reply_text(f"Terjadi kesalahan: {e}")

# --- Lihat ringkasan saldo ---
async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    SELECT 
        SUM(CASE WHEN type='pemasukan' THEN amount ELSE 0 END),
        SUM(CASE WHEN type='pengeluaran' THEN amount ELSE 0 END)
    FROM transactions
    WHERE user_id=?
    """, (user_id,))
    income, expense = cur.fetchone()
    conn.close()

    income = income or 0
    expense = expense or 0
    balance = income - expense

    await update.message.reply_text(
        f"💰 Ringkasan Keuangan Anda:\n"
        f"Total Pemasukan: Rp{income:,.0f}\n"
        f"Total Pengeluaran: Rp{expense:,.0f}\n"
        f"Saldo: Rp{balance:,.0f}"
    )

# --- Export data ke CSV ---
async def export_csv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    SELECT id, type, amount, category, note, created_at 
    FROM transactions
    WHERE user_id=?
    ORDER BY created_at ASC
    """, (user_id,))
    rows = cur.fetchall()
    conn.close()

    if not rows:
        await update.message.reply_text("Belum ada transaksi.")
        return

    filename = f"transactions_{user_id}.csv"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("ID,Type,Amount,Category,Note,Created_At\n")
        for r in rows:
            f.write(",".join(map(str, r)) + "\n")

    await update.message.reply_document(open(filename, "rb"))

# --- Start command ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hai! Saya FinBot.\n\n"
        "Perintah yang bisa digunakan:\n"
        "/tambah pemasukan 50000 gaji\n"
        "/tambah pengeluaran 25000 makan\n"
        "/ringkasan - lihat total saldo\n"
        "/export - simpan ke file CSV"
    )

# --- Main ---
def main():
    setup_database()

    app = ApplicationBuilder().token("8190800633:AAEWOnVDp8CDJKSRCO8HxZ0rKRfYAKsypw4").build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tambah", add_transaction))
    app.add_handler(CommandHandler("ringkasan", summary))
    app.add_handler(CommandHandler("export", export_csv))

    print("🤖 FinBot sedang berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
