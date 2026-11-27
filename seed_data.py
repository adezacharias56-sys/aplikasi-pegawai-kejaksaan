import random

NAMA_DEPAN = [
    "Agus", "Budi", "Citra", "Dewi", "Eko", "Fitri", "Gilang", "Hana", "Indra", "Joko",
    "Kartika", "Lukman", "Maya", "Nanda", "Oscar", "Putri", "Rama", "Sari", "Taufik", "Utami",
    "Vina", "Wahyu", "Yanti", "Zaki", "Ayu", "Bayu", "Dina", "Fajar", "Hendra", "Lestari",
    "Rizky", "Siti", "Wulan", "Yusuf", "Adit", "Bella", "Dodi", "Erna", "Farhan", "Gita",
    "Haris", "Intan", "Kevin", "Mega", "Nova", "Reza", "Sinta", "Tegar", "Widi", "Yulia"
]

NAMA_BELAKANG = [
    "Pratama", "Wijaya", "Santoso", "Lestari", "Kurniawan", "Hidayat", "Susanto", "Nugroho",
    "Siregar", "Nasution", "Mahendra", "Saputra", "Utomo", "Rahmawati", "Puspitasari",
    "Kosasih", "Halim", "Gunawan", "Firmansyah", "Wibowo", "Mulyadi", "Permana", "Suryadi",
    "Hartono", "Anggraini"
]

JABATAN_KEJAKSAAN = [
    ("Jaksa Fungsional Pratama", "Jaksa Madya (IV/a)", "Pidana Umum (Pidum)"),
    ("Jaksa Fungsional Muda", "Jaksa Muda (III/d)", "Pidana Khusus (Pidsus)"),
    ("Kasubsi Penuntutan", "Jaksa Muda (III/c)", "Pidana Umum (Pidum)"),
    ("Kasubsi Penyidikan", "Jaksa Muda (III/c)", "Pidana Khusus (Pidsus)"),
    ("Kasubsi Perdata & TUN", "Ajun Jaksa (III/b)", "Perdata & Tata Usaha Negara (Datun)"),
    ("Kasubsi Intelijen", "Ajun Jaksa (III/b)", "Intelijen"),
    ("Staf Tata Usaha", "Pengatur Muda Tk. I (II/b)", "Pembinaan"),
    ("Analis Barang Bukti", "Pengatur (II/c)", "Pengelolaan Barang Bukti & Rampasan"),
    ("Pranata Keuangan APBN", "Penata Muda (III/a)", "Pembinaan"),
    ("Analis Perkara Peradilan", "Penata Muda Tk. I (III/b)", "Pidana Umum (Pidum)")
]

STATUS_KEPEGAWAIAN = ["PNS", "PPPK", "CPNS"]
STATUS_AKTIF = ["Aktif", "Aktif", "Aktif", "Aktif", "Cuti", "Tugas Belajar"]


def buat_50_data_pegawai():
    rng = random.Random(2026)
    data = []

    for i in range(1, 51):
        thn_lahir = rng.randint(1972, 2001)
        bln_lahir = rng.randint(1, 12)
        tgl_lahir = rng.randint(1, 28)
        thn_angkat = max(thn_lahir + 22, rng.randint(2005, 2025))
        bln_angkat = rng.randint(1, 12)
        jk = "P" if i % 2 == 0 else "L"
        urut = f"{i:03d}"

        nip = f"{thn_lahir:04d}{bln_lahir:02d}{tgl_lahir:02d}{thn_angkat:04d}{bln_angkat:02d}{jk}{urut}"
        nama = f"{NAMA_DEPAN[i - 1]} {rng.choice(NAMA_BELAKANG)}"
        jabatan, golongan, bidang = JABATAN_KEJAKSAAN[(i - 1) % len(JABATAN_KEJAKSAAN)]
        status_pegawai = STATUS_KEPEGAWAIAN[0] if i <= 40 else rng.choice(STATUS_KEPEGAWAIAN)
        status_aktif = rng.choice(STATUS_AKTIF)
        tmt = f"{thn_angkat}-{bln_angkat:02d}-01"
        no_hp = f"08{rng.randint(11, 99)}{rng.randint(1000, 9999)}{rng.randint(1000, 9999)}"
        email = f"pegawai{i:02d}.kejaksaan@go.id"

        data.append({
            "nip": nip,
            "nama_lengkap": nama,
            "jabatan": jabatan,
            "golongan": golongan,
            "bidang": bidang,
            "status_pegawai": status_pegawai,
            "status_aktif": status_aktif,
            "tmt": tmt,
            "no_hp": no_hp,
            "email": email,
        })

    return data