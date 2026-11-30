# Netflix Slovakia Katalóg

Interaktívny katalóg 815 seriálov dostupných na Netflix SK s CSFD ratingom ≥75%.

**Vlastnosti:**
- 🔍 Vyhľadávanie podľa názvu
- 📊 Filter podľa žánru a minimálneho ratingu
- 📱 Mobilne optimalizované rozhranie
- 🎬 Priame odkazy na Netflix

**Zdroj:** ČSFD.sk Netflix VOD katalóg (november 2026)

## Spustenie

```bash
npm install
npm run build  # ak sa použije CF Pages
```

Alebo prímo otvoriť `index.html` v prehliadači (bez servera).

## Deployment

1. Push do GitHub (private repo)
2. Cloudflare Pages: `index.html` je static HTML + JSON
3. Env: žiadne potrebné

Viac: https://developers.cloudflare.com/pages/get-started/
