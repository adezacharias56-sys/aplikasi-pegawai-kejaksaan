"""Aplikasi Kepegawaian Kantor Kejaksaan Kupang (satu file: app.py)."""
import csv
import io
import os
import random
import secrets
from datetime import date, datetime
from functools import wraps

from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, session, url_for)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, case, func, or_
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
_url = os.getenv("DATABASE_URL") or "sqlite:///kejaksaan.db"
if _url.startswith("postgres://"):
    _url = _url.replace("postgres://", "postgresql://", 1)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "dev-only"),
    SQLALCHEMY_DATABASE_URI=_url,
    SESSION_COOKIE_SAMESITE="Lax",
    ADMIN_USER=os.getenv("ADMIN_USER", "admin"),
    ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD", "admin123"),
    ADMIN_NAMA=os.getenv("ADMIN_NAMA", "Administrator"),
)
db = SQLAlchemy(app)
app.jinja_env.filters["rupiah"] = lambda n: "Rp" + f"{int(n or 0):,}".replace(",", ".")

# ============================ MODEL ============================
BIDANG = [
    "Pimpinan", "Pembinaan", "Intelijen", "Tindak Pidana Umum",
    "Tindak Pidana Khusus", "Perdata dan TUN",
    "Pemulihan Aset dan Barang Bukti", "Pengamanan",
]
STATUS = ["PNS", "PPPK", "Honorer"]
# Gaji pokok contoh per golongan (angka perkiraan untuk demo, bukan data resmi).
GAJI_POKOK = {"II/a": 2_200_000, "II/c": 2_400_000, "II/d": 2_500_000,
              "III/a": 2_800_000, "III/c": 3_200_000, "III/d": 3_500_000,
              "IV/a": 3_800_000, "IV/c": 4_300_000}


class Pengguna(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    nama = db.Column(db.String(80), nullable=False)
    peran = db.Column(db.String(20), default="Admin")
    sandi_hash = db.Column(db.String(255), nullable=False)

    def atur_sandi(self, sandi):
        self.sandi_hash = generate_password_hash(sandi)

    def cek_sandi(self, sandi):
        return check_password_hash(self.sandi_hash, sandi)


class Pegawai(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nip = db.Column(db.String(18), unique=True, nullable=False)
    nama = db.Column(db.String(120), nullable=False)
    jenis_kelamin = db.Column(db.String(1), nullable=False)  # L / P
    tempat_lahir = db.Column(db.String(60))
    tanggal_lahir = db.Column(db.Date)
    jabatan = db.Column(db.String(100), nullable=False)
    bidang = db.Column(db.String(60), nullable=False)
    golongan = db.Column(db.String(10))
    pendidikan = db.Column(db.String(10))
    status = db.Column(db.String(20), default="PNS")
    no_hp = db.Column(db.String(20))
    aktif = db.Column(db.Boolean, default=True, nullable=False)
    gaji_pokok = db.Column(db.Integer, default=0)


class Absensi(db.Model):
    __table_args__ = (UniqueConstraint("pegawai_id", "tanggal"),)
    id = db.Column(db.Integer, primary_key=True)
    pegawai_id = db.Column(db.Integer, db.ForeignKey("pegawai.id"), nullable=False)
    tanggal = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(10), nullable=False)  # Hadir/Izin/Sakit/Alpa
    pegawai = db.relationship(
        "Pegawai", backref=db.backref("absensi", cascade="all, delete-orphan"))


# ============================ DATA CONTOH (55 pegawai fiktif) ============================
DEPAN = ["Yohanes", "Maria", "Markus", "Elisabeth", "Daniel", "Debora", "Yosef",
         "Fransiska", "Imanuel", "Rosalinda", "Samuel", "Agustina", "Alexander",
         "Yuliana", "Petrus", "Marlina", "Ferdinand", "Natalia", "Obed", "Sherly",
         "Antonius", "Veronika", "Frans", "Ruth", "Stefanus", "Melkianus", "Ester",
         "Ezra", "Theresia", "Andreas"]
BELAKANG = ["Lay", "Nenabu", "Manafe", "Pello", "Taebenu", "Bessie", "Ndun",
            "Tefa", "Fanggidae", "Ratu", "Messakh", "Lado", "Nubatonis", "Amtiran",
            "Seran", "Bria", "Kolimon", "Sabuna", "Pandie", "Dethan", "Foeh",
            "Loe", "Radja", "Bunga", "Tanesib"]

# (jabatan, bidang, golongan, jumlah)
STRUKTUR = [
    ("Kepala Kejaksaan Negeri", "Pimpinan", "IV/c", 1),
    ("Kepala Sub Bagian Pembinaan", "Pembinaan", "III/d", 1),
    ("Staf Tata Usaha", "Pembinaan", "II/c", 10),
    ("Bendahara", "Pembinaan", "III/a", 1),
    ("Kepala Seksi Intelijen", "Intelijen", "IV/a", 1),
    ("Jaksa Fungsional Intelijen", "Intelijen", "III/c", 4),
    ("Kepala Seksi Tindak Pidana Umum", "Tindak Pidana Umum", "IV/a", 1),
    ("Jaksa Fungsional Pidum", "Tindak Pidana Umum", "III/d", 8),
    ("Kepala Seksi Tindak Pidana Khusus", "Tindak Pidana Khusus", "IV/a", 1),
    ("Jaksa Fungsional Pidsus", "Tindak Pidana Khusus", "III/d", 8),
    ("Kepala Seksi Perdata dan TUN", "Perdata dan TUN", "IV/a", 1),
    ("Jaksa Pengacara Negara", "Perdata dan TUN", "III/c", 5),
    ("Kepala Seksi Pemulihan Aset dan Barang Bukti", "Pemulihan Aset dan Barang Bukti", "IV/a", 1),
    ("Pengelola Barang Bukti", "Pemulihan Aset dan Barang Bukti", "II/d", 5),
    ("Petugas Keamanan", "Pengamanan", "II/a", 4),
    ("Pengemudi", "Pengamanan", "II/a", 3),
]


def isi_data_awal(db):
    if Pegawai.query.count():
        return
    rnd = random.Random(2026)
    pakai, semua, n = set(), [], 0
    for jabatan, bidang, gol, jml in STRUKTUR:
        for _ in range(jml):
            while True:
                nama = f"{rnd.choice(DEPAN)} {rnd.choice(BELAKANG)}"
                if nama not in pakai:
                    pakai.add(nama)
                    break
            lahir = date(rnd.randint(1968, 1999), rnd.randint(1, 12), rnd.randint(1, 28))
            n += 1
            nip = f"{lahir:%Y%m%d}{rnd.randint(2010, 2022)}{rnd.randint(1, 12):02d}{rnd.choice('12')}{n:03d}"
            status = rnd.choice(["PNS", "PPPK", "Honorer"]) if gol.startswith("II") else "PNS"
            semua.append(Pegawai(
                nip=nip, nama=nama, jenis_kelamin=rnd.choice("LP"),
                tempat_lahir=rnd.choice(["Kupang", "Soe", "Kefamenanu", "Atambua", "Rote", "Ende"]),
                tanggal_lahir=lahir, jabatan=jabatan, bidang=bidang, golongan=gol,
                pendidikan="S2" if gol.startswith("IV") else ("S1" if gol.startswith("III") else "SMA"),
                status=status, aktif=(n % 19 != 0),
                gaji_pokok=2_000_000 if status == "Honorer" else GAJI_POKOK[gol],
                no_hp=f"0812{rnd.randint(10000000, 99999999)}"))
    db.session.add_all(semua)
    db.session.commit()
    for p in semua:  # absensi contoh untuk hari ini
        if p.aktif and rnd.random() < 0.95:
            s = rnd.choices(["Hadir", "Izin", "Sakit"], [88, 6, 6])[0]
            db.session.add(Absensi(pegawai_id=p.id, tanggal=date.today(), status=s))
    db.session.commit()


# ============================ LOGIN ============================
def login_wajib(f):
    @wraps(f)
    def pembungkus(*a, **kw):
        if not session.get("pengguna_id"):
            return redirect(url_for("masuk"))
        return f(*a, **kw)
    return pembungkus


@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    if request.method == "POST":
        u = Pengguna.query.filter_by(username=request.form["username"].strip()).first()
        if u and u.cek_sandi(request.form["password"]):
            session.clear()
            session["pengguna_id"] = u.id
            return redirect(url_for("dasbor"))
        flash("Username atau password salah.", "error")
    return render_template("login.html")


@app.route("/keluar", methods=["POST"])
def keluar():
    session.clear()
    return redirect(url_for("masuk"))


@app.route("/healthz")
def healthz():
    return {"status": "ok"}


# ============================ DASHBOARD ============================
def _hitung(kolom):
    return (db.session.query(kolom, func.count()).filter(Pegawai.aktif.is_(True))
            .group_by(kolom).order_by(func.count().desc()).all())


@app.route("/")
@login_wajib
def dasbor():
    per_bidang, per_status = _hitung(Pegawai.bidang), _hitung(Pegawai.status)
    return render_template(
        "index.html",
        total=Pegawai.query.count(),
        aktif=Pegawai.query.filter_by(aktif=True).count(),
        jml_bidang=db.session.query(Pegawai.bidang).distinct().count(),
        hadir=Absensi.query.filter_by(tanggal=date.today(), status="Hadir").count(),
        gaji=db.session.query(func.coalesce(func.sum(Pegawai.gaji_pokok), 0))
              .filter(Pegawai.aktif.is_(True)).scalar(),
        per_bidang=per_bidang, per_status=per_status,
        maks_bidang=max([j for _, j in per_bidang] or [1]),
        maks_status=max([j for _, j in per_status] or [1]),
        terbaru=Pegawai.query.order_by(Pegawai.id.desc()).limit(5).all())


# ============================ PEGAWAI ============================
@app.route("/pegawai")
@login_wajib
def pegawai_daftar():
    q = request.args.get("q", "").strip()
    bidang = request.args.get("bidang", "")
    query = Pegawai.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Pegawai.nama.ilike(like), Pegawai.nip.like(like),
                                 Pegawai.jabatan.ilike(like)))
    if bidang:
        query = query.filter_by(bidang=bidang)
    data = query.order_by(Pegawai.golongan.desc(), Pegawai.nama).paginate(
        page=request.args.get("page", 1, type=int), per_page=15, error_out=False)
    return render_template("daftar_pegawai.html", data=data, q=q, bidang=bidang,
                           daftar_bidang=BIDANG)


def _isi(p):
    f = request.form
    p.nip, p.nama = f["nip"].strip(), f["nama"].strip()
    p.jenis_kelamin, p.tempat_lahir = f["jenis_kelamin"], f.get("tempat_lahir")
    if f.get("tanggal_lahir"):
        p.tanggal_lahir = datetime.strptime(f["tanggal_lahir"], "%Y-%m-%d").date()
    p.jabatan, p.bidang = f["jabatan"], f["bidang"]
    p.golongan, p.pendidikan = f.get("golongan"), f.get("pendidikan")
    p.status, p.no_hp = f.get("status", "PNS"), f.get("no_hp")
    p.aktif = "aktif" in f
    p.gaji_pokok = int(f.get("gaji_pokok") or GAJI_POKOK.get(p.golongan, 0))


@app.route("/pegawai/baru", methods=["GET", "POST"])
@app.route("/pegawai/<int:id>/ubah", methods=["GET", "POST"])
@login_wajib
def pegawai_form(id=None):
    p = db.get_or_404(Pegawai, id) if id else Pegawai()
    if request.method == "POST":
        dup = Pegawai.query.filter(Pegawai.nip == request.form["nip"].strip(),
                                   Pegawai.id != (id or 0)).first()
        if dup:
            flash("NIP sudah terdaftar atas nama " + dup.nama + ".", "error")
        else:
            _isi(p)
            db.session.add(p)
            db.session.commit()
            flash("Data pegawai disimpan.", "ok")
            return redirect(url_for("pegawai_daftar"))
    return render_template("formulir.html", p=p, daftar_bidang=BIDANG,
                           daftar_status=STATUS)


@app.route("/pegawai/<int:id>/hapus", methods=["POST"])
@login_wajib
def pegawai_hapus(id):
    db.session.delete(db.get_or_404(Pegawai, id))
    db.session.commit()
    flash("Data pegawai dihapus.", "ok")
    return redirect(url_for("pegawai_daftar"))


# ============================ ABSENSI ============================
PILIHAN = ["Hadir", "Izin", "Sakit", "Alpa"]


@app.route("/absensi", methods=["GET", "POST"])
@login_wajib
def absensi():
    hari = date.today()
    pegawai = Pegawai.query.filter_by(aktif=True).order_by(Pegawai.nama).all()
    ada = {a.pegawai_id: a for a in Absensi.query.filter_by(tanggal=hari)}
    if request.method == "POST":
        for p in pegawai:
            s = request.form.get(f"s_{p.id}")
            if s in PILIHAN:
                if p.id in ada:
                    ada[p.id].status = s
                else:
                    db.session.add(Absensi(pegawai_id=p.id, tanggal=hari, status=s))
        db.session.commit()
        flash("Absensi hari ini disimpan.", "ok")
        return redirect(url_for("absensi"))
    return render_template("absensi.html", pegawai=pegawai, ada=ada, hari=hari,
                           pilihan=PILIHAN)


# ============================ PENGGAJIAN ============================
@app.route("/penggajian")
@login_wajib
def penggajian():
    pegawai = (Pegawai.query.filter_by(aktif=True)
               .order_by(Pegawai.golongan.desc(), Pegawai.nama).all())
    return render_template("penggajian.html", pegawai=pegawai,
                           total=sum(p.gaji_pokok or 0 for p in pegawai))


# ============================ LAPORAN ============================
def _rekap(kolom):
    aktif = case((Pegawai.aktif.is_(True), 1), else_=0)
    gaji = case((Pegawai.aktif.is_(True), Pegawai.gaji_pokok), else_=0)
    return (db.session.query(kolom, func.count(), func.sum(aktif), func.sum(gaji))
            .group_by(kolom).order_by(kolom).all())


@app.route("/laporan")
@login_wajib
def laporan():
    absen = dict(db.session.query(Absensi.status, func.count())
                 .filter(Absensi.tanggal == date.today()).group_by(Absensi.status).all())
    return render_template("laporan.html", bidang=_rekap(Pegawai.bidang),
                           golongan=_rekap(Pegawai.golongan),
                           status=_rekap(Pegawai.status), absen=absen)


@app.route("/laporan/pegawai.csv")
@login_wajib
def laporan_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["NIP", "Nama", "L/P", "Jabatan", "Bidang", "Golongan",
                "Pendidikan", "Status", "Aktif", "Gaji pokok"])
    for p in Pegawai.query.order_by(Pegawai.nama):
        w.writerow(["\t" + p.nip, p.nama, p.jenis_kelamin, p.jabatan, p.bidang,
                    p.golongan, p.pendidikan, p.status,
                    "Ya" if p.aktif else "Tidak", p.gaji_pokok])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=pegawai-kejari-kupang.csv"})


# ============================ KEAMANAN & MULAI ============================
@app.before_request
def periksa_csrf():
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("_csrf", ""), session.get("_csrf", "")):
            abort(400)


@app.context_processor
def konteks():
    session.setdefault("_csrf", secrets.token_hex(16))
    pid = session.get("pengguna_id")
    return {"csrf": session["_csrf"],
            "pengguna": db.session.get(Pengguna, pid) if pid else None}


with app.app_context():
    db.create_all()
    if not Pengguna.query.first():
        admin = Pengguna(username=app.config["ADMIN_USER"],
                         nama=app.config["ADMIN_NAMA"], peran="Admin")
        admin.atur_sandi(app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
        db.session.commit()
    isi_data_awal(db)

if __name__ == "__main__":
    app.run(debug=True)