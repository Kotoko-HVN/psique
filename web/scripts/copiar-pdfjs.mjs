// Copia cmaps, fontes padrão e wasm do pdf.js para public/pdfjs (servidos do mesmo domínio, sem CDN).
import { cpSync, mkdirSync } from 'node:fs'
for (const d of ['cmaps', 'standard_fonts', 'wasm']) {
  mkdirSync('public/pdfjs', { recursive: true })
  cpSync(`node_modules/pdfjs-dist/${d}`, `public/pdfjs/${d}`, { recursive: true })
}
