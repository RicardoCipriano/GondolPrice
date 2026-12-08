# GondolPrice — Editor E-Paper Studio (ESL)

Editor visual standalone para criação, visualização realista e exportação pixel-perfect de templates para **Etiquetas Eletrônicas de Gôndola (ESL)** — compatível com modelos **Hypoink**, **Zkong** e **Spectra 6 (6 cores)**.

## Principais Recursos

- **Motor Python Pixel-Perfect (`studio_renderer.py`)**: renderização fiel em paletas `BW`, `BWR`, `BWRY` e `6C (Spectra 6)` com hinting 1-bit nativo para textos pequenos e paleta estendida **GondolTone**.
- **Editor Visual Drag & Drop**: 22 tipos de blocos (Texto, Preço Split, Código de Barras EAN-13, QR Code, Formas, Selos de Varejo, Caixa Atacarejo, Ícones de Setor, Imagens com Dithering, Data/Hora e Expressões).
- **Mockup Realista da Etiqueta Física**: pré-visualização ao vivo na carcaça do modelo selecionado (Hypoink, Zkong e Spectra 6) + modal de Preview E-Paper e exportação PNG `1:1`.
- **Persistência em SQLite (`studio_db.py`)**: armazenamento local em modo WAL para templates, catálogo de modelos ESL, uploads e sessões administrativas.
- **Autenticação Administrativa**: tela de login dedicada (`/login`) com hash PBKDF2-HMAC-SHA256 e cookie `HttpOnly`.

## Como Executar Localmente

```bash
pip install -r requirements.txt
python studio_app.py
```

Acesse no navegador: **http://127.0.0.1:8765**

- **Usuário padrão:** `gondolprice`
- **Senha padrão:** `gondoladmin`
