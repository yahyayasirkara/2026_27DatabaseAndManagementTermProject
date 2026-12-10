// Otel Rezervasyon Sistemi - basit arayüz (HTML/CSS/JS). API aynı sunucudan (/api/...) çağrılır.
let token = localStorage.getItem('token');
let kullanici = JSON.parse(localStorage.getItem('kullanici') || 'null');

const $ = (s) => document.querySelector(s);
const personelMi = () => kullanici && ['resepsiyon', 'yönetici'].includes(kullanici.rol);
const esc = (m) => String(m ?? '').replace(/[&<>"']/g,
  (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

async function api(yol, yontem = 'GET', govde) {
  const baslik = { 'Content-Type': 'application/json' };
  if (token) baslik.Authorization = 'Bearer ' + token;
  const r = await fetch(yol, { method: yontem, headers: baslik, body: govde ? JSON.stringify(govde) : undefined });
  const veri = await r.json().catch(() => ({}));
  if (r.status === 401 && token) cikisYap();
  if (!r.ok) throw new Error(veri.hata || 'Bir hata oluştu');
  return veri;
}

function mesaj(metin, hata = false) {
  $('#mesaj').textContent = metin;
  $('#mesaj').className = hata ? 'hata' : 'basari';
}
async function dene(islem) {
  try { await islem(); } catch (e) { mesaj(e.message, true); }
}

// tablo üretici: basliklar = [..], satirlar = [[hücre html, ...], ...]
function tablo(basliklar, satirlar) {
  if (!satirlar.length) return '<p>Kayıt bulunamadı.</p>';
  return '<table><tr>' + basliklar.map((b) => `<th>${b}</th>`).join('') + '</tr>' +
    satirlar.map((s) => '<tr>' + s.map((h) => `<td>${h}</td>`).join('') + '</tr>').join('') + '</table>';
}
const btn = (yazi, eylem, id, sinif = '') =>
  `<button class="${sinif}" data-eylem="${eylem}" data-id="${id}">${yazi}</button>`;

// ---------- giriş / kayıt / çıkış ----------
$('#giris-form').onsubmit = (e) => {
  e.preventDefault();
  dene(async () => {
    const v = await api('/api/auth/giris', 'POST',
      { kullanici_adi: $('#kullanici_adi').value, sifre: $('#sifre').value });
    token = v.access_token;
    kullanici = v.kullanici;
    localStorage.setItem('token', token);
    localStorage.setItem('kullanici', JSON.stringify(kullanici));
    mesaj('');
    goster();
  });
};

$('#kayit-form').onsubmit = (e) => {
  e.preventDefault();
  dene(async () => {
    await api('/api/auth/kayit', 'POST', Object.fromEntries(new FormData(e.target)));
    mesaj('Kayıt başarılı, şimdi giriş yapabilirsiniz.');
    e.target.reset();
  });
};

function cikisYap() {
  token = null; kullanici = null;
  localStorage.clear();
  goster();
}
$('#cikis-btn').onclick = cikisYap;

// ---------- sekmeler ----------
const SEKMELER = [
  { id: 'musait', ad: 'Müsait Odalar', herkes: true },
  { id: 'rezervasyon', ad: 'Rezervasyonlar', herkes: true },
  { id: 'oda', ad: 'Odalar', personel: true },
  { id: 'konaklama', ad: 'Konaklama', personel: true },
];

function goster() {
  const girisli = !!token && !!kullanici;
  $('#giris-alani').hidden = girisli;
  $('#uygulama').hidden = !girisli;
  $('#kullanici-bilgi').hidden = !girisli;
  if (!girisli) return;

  $('#kullanici-ad').textContent = `${kullanici.kullanici_adi} (${kullanici.rol})`;
  $('#misafir-kutu').hidden = !personelMi();
  $('#sekmeler').innerHTML = SEKMELER
    .filter((s) => s.herkes || (s.personel && personelMi()))
    .map((s) => `<button data-sekme="${s.id}">${s.ad}</button>`).join('');
  sekmeAc('musait');
}

function sekmeAc(id) {
  document.querySelectorAll('.sekme').forEach((d) => (d.hidden = d.id !== 'sekme-' + id));
  document.querySelectorAll('#sekmeler button').forEach((b) => b.classList.toggle('aktif', b.dataset.sekme === id));
  mesaj('');
  if (id === 'rezervasyon') dene(rezervasyonlariYukle);
  if (id === 'oda') dene(odalariYukle);
  if (id === 'konaklama') dene(konaklamalariYukle);
}

// ---------- müsait odalar + rezervasyon oluşturma ----------
$('#arama-form').onsubmit = (e) => {
  e.preventDefault();
  dene(async () => {
    const giris = $('#giris_tarihi').value, cikis = $('#cikis_tarihi').value;
    const odalar = await api(`/api/rezervasyonlar/musait-odalar?giris=${giris}&cikis=${cikis}`);
    $('#musait-liste').innerHTML = tablo(['Oda No', 'Tip', 'Toplam Fiyat', ''],
      odalar.map((o) => [esc(o.oda_numarasi), esc(o.tip_adi), esc(o.toplam_fiyat) + ' ₺',
        btn('Rezervasyon Yap', 'rezervasyonYap', o.oda_id, 'yesil')]));
  });
};

async function rezervasyonYap(odaId) {
  const govde = {
    oda_id: Number(odaId),
    giris_tarihi: $('#giris_tarihi').value,
    cikis_tarihi: $('#cikis_tarihi').value,
    kisi_sayisi: Number($('#kisi_sayisi').value),
  };
  if (personelMi()) {
    if (!$('#misafir_id').value) throw new Error('Personel için Misafir ID girilmelidir.');
    govde.misafir_id = Number($('#misafir_id').value);
  }
  const v = await api('/api/rezervasyonlar/', 'POST', govde);
  mesaj(v.mesaj + ' (No: ' + v.id + ')');
  $('#arama-form').requestSubmit();
}

// ---------- rezervasyonlar ----------
async function rezervasyonlariYukle() {
  const liste = await api('/api/rezervasyonlar/');
  $('#rezervasyon-liste').innerHTML = tablo(
    ['ID', 'Misafir', 'Oda', 'Giriş', 'Çıkış', 'Kişi', 'Durum', ''],
    liste.map((r) => {
      let islem = '';
      if (personelMi() && r.durum === 'beklemede') islem += btn('Onayla', 'rezervasyonDurum:onaylı', r.id, 'yesil');
      if (['beklemede', 'onaylı'].includes(r.durum)) islem += btn('İptal', 'rezervasyonDurum:iptal', r.id, 'kirmizi');
      return [r.id, esc(r.misafir_ad_soyad), esc(r.oda_numarasi), r.giris_tarihi, r.cikis_tarihi,
        r.kisi_sayisi, `<span class="rozet">${esc(r.durum)}</span>`, islem];
    }));
}

async function rezervasyonDurum(id, durum) {
  const v = await api(`/api/rezervasyonlar/${id}/durum`, 'PATCH', { durum });
  mesaj(v.mesaj);
  await rezervasyonlariYukle();
}

// ---------- odalar (personel) ----------
async function odalariYukle() {
  const liste = await api('/api/odalar/');
  $('#oda-liste').innerHTML = tablo(['ID', 'Oda No', 'Kat', 'Tip', 'Kapasite', 'Durum', ''],
    liste.map((o) => [o.id, esc(o.oda_numarasi), o.kat, esc(o.tip_adi), o.kapasite,
      `<span class="rozet">${esc(o.durum)}</span>`,
      o.durum === 'temizlikte' ? btn('Temizlendi', 'temizlikTamam', o.id, 'yesil') : '']));
}

async function temizlikTamam(odaId) {
  const personelId = prompt('Temizliği yapan kat görevlisinin personel ID\'si:');
  if (!personelId) return;
  const v = await api('/api/temizlik/', 'POST', { oda_id: Number(odaId), personel_id: Number(personelId) });
  mesaj(v.mesaj + ' - oda durumu: ' + v.oda_durumu);
  await odalariYukle();
}

// ---------- konaklama: check-in / hizmet / check-out ----------
async function konaklamalariYukle() {
  const liste = await api('/api/konaklamalar/?aktif=1');
  $('#konaklama-liste').innerHTML = tablo(['ID', 'Misafir', 'Oda', 'Giriş', 'Planlanan Çıkış', ''],
    liste.map((k) => [k.id, esc(k.misafir_ad_soyad), esc(k.oda_numarasi), esc(k.gercek_giris_zamani),
      k.cikis_tarihi, btn('Hizmet Ekle', 'hizmetEkle', k.id) + btn('Check-out', 'checkOut', k.id, 'kirmizi')]));
}

$('#checkin-form').onsubmit = (e) => {
  e.preventDefault();
  dene(async () => {
    const v = await api('/api/konaklamalar/check-in', 'POST',
      { rezervasyon_id: Number($('#checkin_rezervasyon_id').value) });
    mesaj(v.mesaj);
    e.target.reset();
    await konaklamalariYukle();
  });
};

async function hizmetEkle(konaklamaId) {
  const ekHizmetId = prompt('Ek hizmet ID (1: ilk hizmet, ...):');
  if (!ekHizmetId) return;
  const adet = prompt('Adet:', '1');
  const v = await api(`/api/konaklamalar/${konaklamaId}/hizmetler`, 'POST',
    { ek_hizmet_id: Number(ekHizmetId), adet: Number(adet || 1) });
  mesaj(v.mesaj);
}

async function checkOut(konaklamaId) {
  const tutar = await api(`/api/konaklamalar/${konaklamaId}/tutar`);
  const odemeTuru = prompt(`Genel toplam: ${tutar.genel_toplam} ₺\nÖdeme türü (kart / nakit):`, 'kart');
  if (!odemeTuru) return;
  const v = await api(`/api/konaklamalar/${konaklamaId}/check-out`, 'POST', { odeme_turu: odemeTuru });
  mesaj(v.mesaj);
  await konaklamalariYukle();
}

// ---------- tıklama olaylarını tek yerden yönet ----------
const eylemler = { rezervasyonYap, rezervasyonDurum, temizlikTamam, hizmetEkle, checkOut };

document.addEventListener('click', (e) => {
  const b = e.target.closest('button[data-eylem]');
  if (b) {
    const [ad, parametre] = b.dataset.eylem.split(':');
    dene(() => (parametre ? eylemler[ad](b.dataset.id, parametre) : eylemler[ad](b.dataset.id)));
    return;
  }
  const s = e.target.closest('button[data-sekme]');
  if (s) sekmeAc(s.dataset.sekme);
});

goster();
