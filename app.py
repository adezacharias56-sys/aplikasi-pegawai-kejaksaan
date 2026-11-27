import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from seed_data import buat_50_data_pegawai

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "kunci-rahasia-kejaksaan-2026")

db_url = os.environ.get("DATABASE_URL", "sqlite:///kepegawaian.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Pegawai(db.Model):
    __tablename__ = "pegawai"

    id = db.Column(db.Integer, primary_key=True)
    nip = db.Column(db.String(25), unique=True, nullable=False)
    nama_lengkap = db.Column(db.String(120), nullable=False)
    jabatan = db.Column(db.String(100), nullable=False)
    golongan = db.Column(db.String(50), nullable=False)
    bidang = db.Column(db.String(100), nullable=False)
    status_pegawai = db.Column(db.String(20), nullable=False, default="PNS")
    status_aktif = db.Column(db.String(30), nullable=False, default="Aktif")
    tmt = db.Column(db.String(20), nullable=False)
    no_hp = db.Column(db.String(25), nullable=False)
    email = db.Column(db.String(120), nullable=False)


def inisialisasi_database():
    db.create_all()
    if Pegawai.query.count() == 0:
        for item in buat_50_data_pegawai():
            db.session.add(Pegawai(**item))
        db.session.commit()


with app.app_context():
    inisialisasi_database()


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    bidang = request.args.get("bidang", "").strip()
    status = request.args.get("status", "").strip()

    query = Pegawai.query
    if q:
        pola = f"%{q}%"
        query = query.filter(
            db.or_(
                Pegawai.nama_lengkap.ilike(pola),
                Pegawai.nip.ilike(pola),
                Pegawai.jabatan.ilike(pola),
            )
        )
    if bidang:
        query = query.filter(Pegawai.bidang == bidang)
    if status:
        query = query.filter(Pegawai.status_aktif == status)

    daftar_pegawai = query.order_by(Pegawai.id.asc()).all()
    semua_pegawai = Pegawai.query.all()

    total_pegawai = len(semua_pegawai)
    total_aktif = sum(1 for p in semua_pegawai if p.status_aktif == "Aktif")
    total_jaksa = sum(1 for p in semua_pegawai if "Jaksa" in p.jabatan)
    daftar_bidang = sorted({p.bidang for p in semua_pegawai})

    return render_template(
        "index.html",
        pegawai_list=daftar_pegawai,
        total_pegawai=total_pegawai,
        total_aktif=total_aktif,
        total_jaksa=total_jaksa,
        daftar_bidang=daftar_bidang,
        q=q,
        bidang_terpilih=bidang,
        status_terpilih=status,
    )


@app.route("/tambah", methods=["GET", "POST"])
def tambah_pegawai():
    if request.method == "POST":
        nip = request.form["nip"].strip()
        if Pegawai.query.filter_by(nip=nip).first():
            flash("NIP sudah terdaftar pada pegawai lain.", "error")
            return redirect(url_for("tambah_pegawai"))

        baru = Pegawai(
            nip=nip,
            nama_lengkap=request.form["nama_lengkap"].strip(),
            jabatan=request.form["jabatan"].strip(),
            golongan=request.form["golongan"].strip(),
            bidang=request.form["bidang"].strip(),
            status_pegawai=request.form["status_pegawai"].strip(),
            status_aktif=request.form["status_aktif"].strip(),
            tmt=request.form["tmt"].strip(),
            no_hp=request.form["no_hp"].strip(),
            email=request.form["email"].strip(),
        )
        db.session.add(baru)
        db.session.commit()
        flash("Data pegawai baru berhasil ditambahkan.", "success")
        return redirect(url_for("index"))

    return render_template("form_pegawai.html", mode="tambah", pegawai=None)


@app.route("/edit/<int:pegawai_id>", methods=["GET", "POST"])
def edit_pegawai(pegawai_id):
    pegawai = Pegawai.query.get_or_404(pegawai_id)
    if request.method == "POST":
        pegawai.nip = request.form["nip"].strip()
        pegawai.nama_lengkap = request.form["nama_lengkap"].strip()
        pegawai.jabatan = request.form["jabatan"].strip()
        pegawai.golongan = request.form["golongan"].strip()
        pegawai.bidang = request.form["bidang"].strip()
        pegawai.status_pegawai = request.form["status_pegawai"].strip()
        pegawai.status_aktif = request.form["status_aktif"].strip()
        pegawai.tmt = request.form["tmt"].strip()
        pegawai.no_hp = request.form["no_hp"].strip()
        pegawai.email = request.form["email"].strip()
        db.session.commit()
        flash("Data pegawai berhasil diperbarui.", "success")
        return redirect(url_for("index"))

    return render_template("form_pegawai.html", mode="edit", pegawai=pegawai)


@app.route("/hapus/<int:pegawai_id>", methods=["POST"])
def hapus_pegawai(pegawai_id):
    pegawai = Pegawai.query.get_or_404(pegawai_id)
    db.session.delete(pegawai)
    db.session.commit()
    flash("Data pegawai berhasil dihapus.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)