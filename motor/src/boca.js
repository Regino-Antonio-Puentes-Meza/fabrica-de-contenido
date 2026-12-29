// La boca al hablar: qué forma toma con cada letra de cada alfabeto, y cuánto se abre en cada instante. Es la única tabla de la
// fábrica: la leen los tres estilos del motor y, desde Python, `herramientas/labios.py` (el «3D realista» de Blender y la
// comprobación de los labios). Las dos versiones del cálculo tienen que dar lo mismo: lo vigila `panel/pruebas/prueba_labios.py`.
//
//   - Las 15 formas son las de siempre en animación (visemas) y llevan el nombre de los gestos de los modelos: `viseme_aa`…
//   - Cada letra se funde con sus vecinas, también de una palabra a la siguiente; la «p», la «b» y la «m» cierran los labios de
//     verdad; y donde no suena nada, la boca queda quieta, con la cara que tenga.
//   - Lo que no está en la tabla (un alfabeto nuevo, los ideogramas, una cifra) mueve la boca de forma genérica: nunca se queda cerrada.
//   - Si la palabra trae sus fonemas con su tiempo (`fonemas: [[símbolo, ini, fin]]`), mandan sobre las letras.
import { limita } from './util.js';

// `formas`: abre, cuánto se abre la boca (0 a 1); ancho, lo que se estira o se redondea en el dibujo; dura, su parte del tiempo de la
// palabra; pesa, cuánto de la forma se hace al hablar (del todo, solo cerrar los labios). `letras` y `fonemas`: con cada forma, las
// letras que la hacen (varias formas seguidas, «kk SS»; ninguna, letra muda). `idiomas`: lo que en ese idioma suena de otra manera; «^» es
// el principio de la palabra y «$» el final. Los alfabetos de la India van todos en el orden del devanagari: basta con escribir ese.
export const TABLA = /* tabla */ {
  "formas": {
    "aa": { "abre": 1, "ancho": 1, "dura": 1.5, "pesa": 1 },
    "E": { "abre": 0.7, "ancho": 1.08, "dura": 1.5, "pesa": 0.92 },
    "I": { "abre": 0.42, "ancho": 1.15, "dura": 1.5, "pesa": 0.85 },
    "O": { "abre": 0.75, "ancho": 0.72, "dura": 1.5, "pesa": 1 },
    "U": { "abre": 0.4, "ancho": 0.52, "dura": 1.5, "pesa": 0.95 },
    "PP": { "abre": 0, "ancho": 1, "dura": 0.8, "pesa": 1 },
    "FF": { "abre": 0.12, "ancho": 1, "dura": 0.8, "pesa": 0.95 },
    "TH": { "abre": 0.28, "ancho": 1, "dura": 0.8, "pesa": 0.7 },
    "DD": { "abre": 0.28, "ancho": 1, "dura": 0.8, "pesa": 0.7 },
    "kk": { "abre": 0.34, "ancho": 1, "dura": 0.8, "pesa": 0.7 },
    "CH": { "abre": 0.28, "ancho": 0.7, "dura": 0.8, "pesa": 0.7 },
    "SS": { "abre": 0.18, "ancho": 1.1, "dura": 0.8, "pesa": 0.7 },
    "nn": { "abre": 0.28, "ancho": 1, "dura": 0.8, "pesa": 0.7 },
    "RR": { "abre": 0.32, "ancho": 0.95, "dura": 0.8, "pesa": 0.7 }
  },
  "letras": {
    "latinas": {
      "aa": "a", "E": "e æ ə", "I": "i y j ı", "O": "o ø œ å", "U": "u ü w", "PP": "b m p", "FF": "f v ph", "TH": "þ ð", "DD": "t d đ th",
      "kk": "k g q c ck", "kk U": "qu", "kk SS": "x", "CH": "š č ž ş ś ć ź ż ch sh sch", "SS": "s z ß ç", "nn": "n l ñ ŋ ł ng", "RR": "r", "": "h"
    },
    "cirilicas": {
      "aa": "а", "E": "э е", "I E": "^е є", "I aa": "я", "I O": "ё", "I U": "ю", "I": "и і ї й ы", "O": "о", "U": "у ў", "PP": "б м п", "FF": "в ф",
      "DD": "т д", "kk": "к г х ґ", "CH": "ш щ ч ж", "SS": "с з ц", "nn": "н л", "RR": "р", "": "ъ ь"
    },
    "griegas": {
      "aa": "α", "E": "ε αι", "I": "ι η υ ει οι υι ϊ ϋ", "O": "ο ω", "U": "ου", "PP": "π μ μπ", "FF": "φ β", "aa FF": "αυ", "E FF": "ευ", "TH": "θ δ", "DD": "τ ντ",
      "kk": "κ γ χ γγ γκ", "SS": "σ ς ζ", "DD SS": "τσ τζ", "kk SS": "ξ", "PP SS": "ψ", "nn": "ν λ", "RR": "ρ"
    },
    "georgianas": {
      "aa": "ა", "E": "ე", "I": "ი", "O": "ო", "U": "უ", "PP": "ბ მ პ ფ", "FF": "ვ", "DD": "თ ტ დ", "kk": "კ ქ გ ყ ხ ღ", "CH": "შ ჩ ჭ ჟ ჯ", "SS": "ს ზ ც ძ წ", "nn": "ნ ლ", "RR": "რ", "": "ჰ"
    },
    "arabes": {
      "aa": "ا أ آ ى ة ع \u064E", "aa nn": "^ال", "U aa nn": "^وال", "PP E nn": "^بال", "I": "ي ی ئ إ \u0650", "U": "و ؤ \u064F", "E": "ے", "PP": "ب م پ", "FF": "ف ڤ", "TH": "ث ذ ظ", "DD": "ت ط د ض ٹ ڈ",
      "kk": "ك ک ق گ خ غ ح", "CH": "ش ج چ ژ", "SS": "س ز ص", "nn": "ل ن ں", "RR": "ر ڑ", "": "ه ہ ھ ۃ ء ـ \u0651 \u0652 \u064B \u064C \u064D"
    },
    "hebreas": {
      "aa": "א ע ה$ ^ה", "I": "י", "O": "ו", "FF E": "^ו", "PP": "^ב מ ם ^פ", "FF": "ב פ ף וו", "DD": "ת ט ד", "kk": "ג ק כ ך ח", "CH": "ש", "SS": "ס ז צ ץ", "nn": "ל נ ן", "RR": "ר", "": "ה"
    },
    "indias": {
      "aa": "अ आ ा", "I": "इ ई ि ी य", "U": "उ ऊ ु ू", "E": "ए ऐ ऍ ऎ े ै ॅ ॆ", "O": "ओ औ ऑ ऒ ो ौ ॉ ॊ ॗ", "RR I": "ऋ ृ ॄ", "PP": "प फ ब भ म", "FF": "व फ़",
      "DD": "ट ठ ड ढ त थ द ध ॎ", "kk": "क ख ग घ ॿ", "CH": "च छ ज झ श ष", "SS": "स ज़", "nn": "ङ ञ ण न ऩ ल ळ ऴ ं ँ ॰ ॺ ॻ ॽ ॾ", "RR": "र ऱ ड़ ढ़ ॼ", "": "ह ः ् ़ ॱ ॲ ॳ"
    },
    "japonesas": {
      "aa": "あ ぁ", "I": "い ぃ", "U": "う ぅ", "E": "え ぇ", "O": "お ぉ を おう", "kk aa": "か が", "kk I": "き ぎ", "kk U": "く ぐ", "kk E": "け げ", "kk O": "こ ご こう ごう",
      "SS aa": "さ ざ", "CH I": "し じ ち ぢ", "SS U": "す ず つ づ", "SS E": "せ ぜ", "SS O": "そ ぞ そう ぞう", "DD aa": "た だ", "DD E": "て で", "DD O": "と ど とう どう",
      "nn aa": "な ら", "nn I": "に り", "nn U": "ぬ る", "nn E": "ね れ", "nn O": "の ろ のう ろう", "aa ": "は", "I ": "ひ", "FF U": "ふ", "E ": "へ", "O ": "ほ ほう",
      "PP aa": "ば ぱ ま", "PP I": "び ぴ み", "PP U": "ぶ ぷ む", "PP E": "べ ぺ め", "PP O": "ぼ ぽ も ぼう ぽう もう", "I aa": "や", "I U": "ゆ", "I O": "よ よう", "U aa": "わ は$", "nn": "ん",
      "CH aa": "しゃ じゃ ちゃ", "CH U": "しゅ じゅ ちゅ", "CH O": "しょ じょ ちょ しょう じょう ちょう", "I aa ": "ゃ", "I U ": "ゅ", "I O ": "ょ ょう", "FF aa": "ふぁ ゔぁ", "FF I": "ふぃ ゔぃ", "FF E": "ふぇ ゔぇ", "FF O": "ふぉ ゔぉ", "FF U ": "ゔ", "DD": "っ", "": "ー"
    },
    "coreanas": {
      "aa": "ㅏ ㅓ", "I aa": "ㅑ ㅕ", "E": "ㅐ ㅔ", "I E": "ㅒ ㅖ", "O": "ㅗ", "I O": "ㅛ", "U": "ㅜ", "I U": "ㅠ", "I": "ㅡ ㅣ ㅢ", "U aa": "ㅘ ㅝ", "U E": "ㅙ ㅚ ㅞ", "U I": "ㅟ",
      "PP": "ㅁ ㅂ ㅃ ㅍ ㅄ ㄻ ㄼ ㄿ", "DD": "ㄷ ㄸ ㅌ", "kk": "ㄱ ㄲ ㅋ ㄳ ㄺ", "CH": "ㅈ ㅉ ㅊ", "SS": "ㅅ ㅆ", "nn": "ㄴ ㄵ ㄶ ㄽ ㄾ ㅀ", "RR": "ㄹ", "": "ㅇ ㅎ"
    }
  },
  "idiomas": {
    "es": { "PP": "v", "kk": "j qu", "kk E": "gue", "kk I": "gui", "SS E": "ce", "SS I": "ci", "I": "ll" },
    "en": {
      "TH": "th", "CH": "j tch dge$ ge$", "CH E": "ge", "CH E nn": "tion sion", "SS": "ce$ se$", "SS E": "ce", "SS I": "ci cy", "": "gh e$", "I": "ee ea y$ ie", "aa": "u", "U": "oo ew ue ui ^who$", "aa U": "ou ow", "E I": "ai ay ey$",
      "O": "oa aw au ough", "aa I": "igh ^i$", "nn": "^kn", "RR": "^wr", "I U": "^you ^u$", "E RR": "ir ur er", "U E RR": "wor", "I RR": "ear", "PP aa I": "^my$ ^by$", "U aa I": "^why$", "DD U": "^to$ ^do$ ^two$", "aa FF": "^of$ have", "U aa nn": "^one ^once",
      "aa RR": "^are$", "SS aa PP": "some", "kk aa PP": "come", "SS E DD": "said", "aa I FF": "ive$", "aa I nn": "ine$ ile$", "aa I PP": "ime$ ipe$", "aa I kk": "ike$", "aa I DD": "ide$ ite$", "aa I SS": "ice$ ise$ ize$", "aa I RR": "ire$",
      "E I FF": "ave$", "E I nn": "ane$ ale$", "E I PP": "ame$ ape$", "E I kk": "ake$", "E I DD": "ade$ ate$", "E I SS": "ace$ ase$ aze$", "E I CH": "age$", "U SS": "use$ uce$", "U DD": "ude$ ute$", "U nn": "une$ ule$", "U PP": "ume$"
    },
    "pt": { "CH": "j x", "CH E": "ge", "CH I": "gi", "SS E": "ce", "SS I": "ci", "kk E": "que gue", "kk I": "qui gui", "nn": "nh lh m$ ns$", "aa U": "ão am$", "U": "o$ os$" },
    "fr": { "CH": "j", "CH E": "ge", "CH I": "gi", "SS E": "ce", "SS I": "ci", "kk": "qu", "U": "ou", "O": "au eau eu œu on om", "E": "é è ê ai ei et$ er$ ez$ est$ in ain ein un", "aa": "an en am em", "U aa": "oi", "U E": "oin", "nn": "gn", "I": "ill", "": "e$ es$ ent$ t$ d$ s$ x$ z$ p$" },
    "de": { "CH DD": "^st", "CH PP": "^sp", "CH": "tsch", "kk": "ch", "FF": "w v", "E": "ä", "I": "ie", "aa I": "ei ai", "O I": "eu äu", "O": "ö" },
    "it": { "kk": "ch gh cch", "CH E": "ce ge sce cie gie cce gge", "CH I": "ci gi sci cci ggi", "CH aa": "cia gia scia ccia ggia", "CH O": "cio gio scio ccio ggio", "CH U": "ciu giu sciu cciu ggiu", "nn": "gn", "nn I": "gli" },
    "nl": { "U": "oe", "kk": "g ch", "FF": "w", "E I": "ij ei", "I": "ie", "aa U": "ou au ui", "O": "eu" },
    "pl": { "CH": "sz cz rz", "FF": "w", "U": "ł ó", "kk": "ch", "O": "ą", "E": "ę", "SS": "c" },
    "cs": { "kk": "ch", "SS": "c", "I E": "ě", "RR": "ř" },
    "sk": { "kk": "ch", "SS": "c" },
    "hu": { "CH": "s cs zs", "SS": "sz c", "nn": "ny", "DD": "gy ty", "I": "ly", "O": "a", "aa": "á" },
    "ro": { "CH": "ș j", "CH E": "ce ge", "CH I": "ci gi", "DD SS": "ț", "E": "ă", "I": "î â", "kk": "ch gh" },
    "hr": { "CH": "đ dž", "SS": "c", "nn": "lj nj" },
    "tr": { "CH": "c ç j", "": "ğ" },
    "sv": { "CH": "sj skj stj tj kj", "CH O": "^kö ^skö", "CH E": "^kä ^skä", "O kk": "^och$", "E": "ä", "O": "ö" },
    "fi": { "U": "y" },
    "bg": { "E": "ъ е", "CH DD": "щ" },
    "id": { "CH": "c j sy", "nn": "ny" },
    "ms": { "CH": "c j sy", "nn": "ny" },
    "ml": { "PP": "ं" },
    "te": { "PP": "ं$" },
    "kn": { "PP": "ं$" },
    "tl": { "nn": "ng" },
    "vi": { "kk": "kh gh", "CH": "tr", "nn": "nh ngh", "SS": "gi d", "E": "ơ", "I": "ư" }
  },
  "fonemas": {
    "aa": "a ɐ ɑ æ ʌ ɶ", "E": "e ɛ ə ɜ ɘ ɚ ɝ ɤ", "I": "i ɪ ɨ ɯ j ɰ", "O": "o ɔ ø œ ɞ ɵ ɒ", "U": "u ʊ ʉ y ʏ w ɥ", "PP": "p b m ɓ ʙ β", "FF": "f v ɸ ʋ ɱ ⱱ", "TH": "θ ð",
    "DD": "t d ʈ ɖ ɗ", "kk": "k g ɡ q x ɣ χ ʁ ħ ʕ c ɟ ɢ ʀ ç", "CH": "ʃ ʒ ʂ ʐ ɕ ʑ tʃ dʒ tʂ dʐ tɕ dʑ", "SS": "s z ɬ ɮ", "nn": "n l ɲ ŋ ʎ ɭ ɳ ɫ ɴ", "RR": "r ɹ ɾ ɻ ɽ ɺ", "": "h ɦ ʔ"
  },
  "coreano": { "delante": "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ", "vocal": "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ", "detras": " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ" },
  "generica": ["DD aa", "nn E", "kk O", "SS I"]
} /* fin de la tabla */;

export const FORMAS = TABLA.formas;
const VOCALES = new Set(['aa', 'E', 'I', 'O', 'U']), LARGO = 4;                 // LARGO: las letras que se miran juntas («tion»)
const nfc = (s) => s.normalize('NFC');
/** { letra(s): [formas] } de un bloque de la tabla. */
function mapa(bloque) {
  const m = new Map();
  for (const [f, letras] of Object.entries(bloque || {})) for (const l of letras.split(' ')) m.set(nfc(l), f.split(' ').filter(Boolean));
  return m;
}
const LETRAS = new Map(Object.values(TABLA.letras).flatMap((b) => [...mapa(b)])), FONEMAS = mapa(TABLA.fonemas), IDIOMA = {};
const deIdioma = (i) => { const b = String(i || '').slice(0, 2).toLowerCase(); return (IDIOMA[b] ||= mapa(TABLA.idiomas[b])); };

const entre = (n, a, b) => n >= a && n <= b;
const ideograma = (n) => entre(n, 0x3400, 0x9fff) || entre(n, 0xf900, 0xfaff) || entre(n, 0x20000, 0x3ffff) || n === 0x3005;
const abyad = (n) => entre(n, 0x5d0, 0x5ea) || entre(n, 0x620, 0x6ff);            // árabe, urdu y hebreo: las vocales cortas no se escriben
const consonanteIndia = (n) => entre(n, 0x915, 0x939) || entre(n, 0x958, 0x95e);      // cada una lleva dentro una «a», si no se le quita
const calla = (n) => entre(n, 0x93e, 0x94d) || entre(n, 0x955, 0x957);                 // otra vocal o el signo que se la quita

/** Las letras como las conoce la tabla: el coreano por sus letras, los katakana en hiragana, la India en devanagari y sin tildes que no cambian el sonido. */
function llano(s, suyas) {
  const C = TABLA.coreano; let r = '';
  for (const c of nfc(s)) {
    let n = c.codePointAt(0);
    if (entre(n, 0xac00, 0xd7a3)) { n -= 0xac00; r += C.delante[Math.floor(n / 588)] + C.vocal[Math.floor((n % 588) / 28)] + C.detras[n % 28].trim(); continue; }
    const d = entre(n, 0x30a1, 0x30f6) ? String.fromCodePoint(n - 0x60) : entre(n, 0x980, 0xd7f) ? String.fromCodePoint(0x900 + (n % 0x80)) : c;
    r += suyas.has(d) || LETRAS.has(d) ? d : d.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  return r;
}

const SIGLA = /^\p{Lu}[\p{Lu}.]+$/u, consonante = (l) => l && !l.some((f) => VOCALES.has(f));
/** Una sigla que no se puede leer de corrido (FBI, GPS, HTML) se dice letra a letra. */
const deletreada = (s, l) => SIGLA.test(s) && (l.every(consonante) || (l.length === 3 && ((consonante(l[0]) && consonante(l[1])) || (consonante(l[1]) && consonante(l[2])))));
const genericas = (n, desde) => Array.from({ length: n }, (_, i) => TABLA.generica[(desde + i) % TABLA.generica.length].split(' ')).flat();

/**
 * Las formas de la boca al decir `texto`, en orden: [[forma, su parte del tiempo]…]. `dur`: lo que dura la palabra, para saber cuántas
 * sílabas caben en lo que no se puede leer (cifras, ideogramas). Vacía si no se pronuncia nada (un guion, unos puntos suspensivos).
 */
export function formas(texto, dur = 0, idioma = '') {
  const suyas = deIdioma(idioma), limpio = nfc(String(texto)).replace(/^[^\p{L}\p{M}\p{N}\p{S}%&@#]+|[^\p{L}\p{M}\p{N}\p{S}%&@#]+$/gu, '');
  if (!limpio) return [];
  const silabas = (tope) => limita(Math.round((dur || 0.2 * tope) * 5.5), 1, tope);
  let v = [];
  if (/\p{N}/u.test(limpio) || !/\p{L}/u.test(limpio)) v = genericas(silabas(12), [...limpio].length);      // cifras y símbolos: se leen, y no se sabe cómo
  else {
    const s = llano(limpio.toLowerCase(), suyas), n = [...s].map((c) => c.codePointAt(0)), L = [...s], de = (i, k) => L.slice(i, i + k).join('');
    const sur = entre(nfc(limpio).codePointAt(0), 0xb00, 0xd7f);                      // Oriya, tamil, telugu, canarés y malayalam dicen la «a» del final
    const sueltas = []; let raras = 0;
    for (let i = 0; i < L.length;) {
      let f = null, k = Math.min(LARGO, L.length - i);
      for (; k > 0 && !f; k--) {
        const t = de(i, k), ini = i === 0, fin = i + k === L.length;
        for (const m of [suyas, LETRAS]) f ||= (ini && fin && m.get('^' + t + '$')) || (ini && m.get('^' + t)) || (fin && m.get(t + '$')) || m.get(t);
      }
      k = f ? k + 1 : 1;
      if (!f) { if (/\p{L}/u.test(L[i])) { const idg = ideograma(n[i]); if (idg || raras++ % 2 === 0) f = genericas(1, n[i]); } }      // un alfabeto que no está: una sílaba cada dos letras
      if (f) {
        const j = i + k, antes = sueltas[sueltas.length - 1];
        if (abyad(n[i]) && consonante(f) && f.length && antes && antes.abyad && consonante(antes.f)) sueltas.push({ f: ['E'], abyad: true });      // la vocal que no se escribe
        sueltas.push({ f, abyad: abyad(n[i]) && f.length > 0 || (abyad(n[i]) && antes?.abyad && n[i] !== 0x652) });
        if (consonanteIndia(n[i])) { const q = L[j] === '़' ? j + 1 : j; if (!calla(n[q] ?? 0) && (q < L.length || sur)) sueltas.push({ f: ['aa'] }); }
      }
      i += k;
    }
    const l = sueltas.map((x) => x.f).filter((f) => f.length);
    v = deletreada(limpio, l) ? l.flatMap((f) => (consonante(f) ? [...f, 'E'] : f)) : l.flat();
  }
  const r = [];
  for (const f of v) if (!r.length || r[r.length - 1][0] !== f) r.push([f, FORMAS[f].dura]);
  if (r.length && !r.some(([f]) => VOCALES.has(f))) r.push(['E', FORMAS.E.dura]);      // sin vocal a la vista («km», «the»), algo se abre
  return r;
}

/** De cuándo a cuándo suena una palabra: `suena`, si se ha medido en la voz (voz.py); si no, de su `ini` a su `fin`. */
const limites = (w) => { const [a, b] = w.suena || [w.ini, w.fin]; return [a, Math.max(b, a + 0.06)]; };

/** Las formas de una palabra con su tramo: [[forma, desde, hasta]…]. Con sus fonemas, a su tiempo; si no, las letras se reparten la palabra. */
function tramos(w, idioma) {
  if (w._boca && w._boca.idioma === idioma) return w._boca.r;
  const [a, b] = limites(w), r = [];
  for (const [s, x, y] of w.fonemas || []) {
    const q = String(s).normalize('NFD').replace(/[^\p{L}]|\p{Lm}/gu, ''), f = FONEMAS.get(q) || [...q].flatMap((c) => FONEMAS.get(c) || []);
    f.forEach((v, i) => { const p = (y - x) / f.length, u = r[r.length - 1]; if (u && u[0] === v && x + i * p - u[2] < 0.02) u[2] = x + (i + 1) * p; else r.push([v, x + i * p, x + (i + 1) * p]); });
  }
  if (!r.length) {
    const l = formas(w.texto, b - a, idioma), total = l.reduce((s, [, d]) => s + d, 0); let x = a;
    for (const [f, d] of l) { const y = x + (d / total) * (b - a); r.push([f, x, y]); x = y; }
  }
  w._boca = { idioma, r }; return r;
}

const suave = (a, b, x) => { const t = limita((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const ADELANTA = 0.02, ANTES = 0.09, DESPUES = 0.09;                                  // segundos: los labios van un poco por delante del sonido; se abren antes de la palabra y se cierran después
/**
 * La boca en el instante `t` de quien dice `palabras` ([{ texto, ini, fin }]): { pesos: { forma: 0..1 }, habla: 0..1, abre: 0..1, ancho }.
 * `abre` es lo que se mide: 0, los labios juntos. Donde no suena nada suyo, todo a cero.
 */
export function bocaEn(palabras, t, idioma = '') {
  const pesos = {}; let habla = 0, puerta = 0, total = 0;
  for (const w of palabras) {
    if (w.ini > t + 0.25) break;
    const [a, b] = limites(w); if (b < t - 0.25) continue;
    const l = tramos(w, idioma); if (!l.length) continue;
    habla = Math.max(habla, suave(a - 0.1, a, t) * suave(b + 0.14, b + 0.02, t)); puerta += suave(a - ANTES, a + 0.02, t) * suave(b + DESPUES, b - 0.02, t);
    const fuerza = 0.92 + (0.16 * (([...String(w.texto)].length * 7) % 5)) / 4;            // unas palabras se dicen con más ganas que otras
    for (const [f, x, y] of l) {
      const e = Math.exp(-0.5 * Math.abs((t - (x + y) / 2 + ADELANTA) / Math.max(0.035, (y - x) * 0.62)) ** 2.4) * FORMAS[f].pesa * (f === 'PP' ? 1 : fuerza);
      if (e > 1e-4) pesos[f] = Math.max(pesos[f] || 0, e);
    }
  }
  puerta = Math.min(1, puerta); const cierre = Math.min(1, pesos.PP || 0); let abre = 0, ancho = 0, suma = 0;
  for (const f in pesos) total += pesos[f];
  for (const f in pesos) {                                                             // al cerrar los labios, lo demás casi desaparece
    pesos[f] *= (f === 'PP' ? 1 : (1 - 0.92 * cierre) / Math.max(1, total)) * puerta;
    abre += pesos[f] * FORMAS[f].abre; ancho += pesos[f] * FORMAS[f].ancho; suma += pesos[f];
  }
  return { pesos, habla, abre: Math.min(1, abre), ancho: suma > 1e-3 ? ancho / suma : 1 };
}

/** La boca de un dibujo (2D y 3D): a saltos de dos fotogramas, como la animación de siempre; y si en ese rato los labios se juntan, salen juntos. */
export function bocaDibujo(palabras, t, idioma = '') {
  const n = Math.floor(t * 15 + 1e-4) / 15, b = [1, 3, 5].map((k) => bocaEn(palabras, n + k / 90, idioma)), junta = b.find((x) => (x.pesos.PP || 0) > 0.8);      // 0,8: juntos de dos a cuatro fotogramas, unos 100 ms, como al hablar
  return junta ? { ...junta, abre: 0 } : b[1];
}
