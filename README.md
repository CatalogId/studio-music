# Studio Music (YuE2)

Studio musik berbasis **YuE2** (`YuE2Pipeline`) yang dapat menghasilkan lagu sekaligus menampilkan **tangga nada, progresi akor, dan partitur notasi balok (ABC)** secara jelas.

## Fitur Utama
- **Generate Lagu & Symbolic Plan**: Mendukung mode `full` (melodi + akor), `melody` (cover), dan `off`.
- **Visualisasi Tangga Nada Jelas**: Menampilkan kunci nada, daftar 7 nada dalam tangga nada, progresi akor, dan partitur SVG interaktif via `abcjs`.
- **Synth Browser & GitHub Pages Ready**: Dapat dijalankan langsung sebagai situs statis di GitHub Pages (dengan pemutar synth Web Audio bawaan), atau dihubungkan ke backend GPU YuE2 (`FastAPI`).

## Menjalankan Backend (Opsional untuk GPU 24GB+ VRAM)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Menjalankan Frontend
```bash
cd frontend
npm install
npm run dev
```
