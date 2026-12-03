use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyString};
use std::collections::{HashMap, HashSet};

type Konum = (u32, u32);
type Ayrım = Vec<(usize, String, usize)>;
type ÇakışmaYerleri = Vec<((String, usize), Vec<(usize, usize)>)>;
type Çakışma = (String, Vec<(String, usize)>, ÇakışmaYerleri);
type Kural = (String, String, String, usize);

const HER_YERDE: &str = "her yerde";

#[derive(Clone, Copy)]
struct KonumBilgisi {
    maske: u64,
    sol: Option<u32>,
    sağ: Option<u32>,
}

#[derive(Clone, Copy)]
enum Atom {
    Sınıf(usize),
    SolHarf(u32),
    SağHarf(u32),
}

struct Sınama {
    ad: String,
    atom: Atom,
}

enum AyrımSonucu {
    Tam(Ayrım),
    Kısmi(Ayrım, Vec<usize>),
    Yok(Vec<usize>),
}

struct Sütun {
    önceki_sıra: usize,
    sütun: usize,
    şimdiki: u32,
    kimlik: usize,
    serbest: bool,
}

struct Öbek {
    anahtarlar: Vec<(u32, usize)>,
    yerler: Vec<Vec<(usize, usize)>>,
    sıra: HashMap<(u32, usize), usize>,
}

impl Öbek {
    fn yeni() -> Self {
        Öbek { anahtarlar: Vec::new(), yerler: Vec::new(), sıra: HashMap::new() }
    }

    fn ekle(&mut self, anahtar: (u32, usize), yer: (usize, usize)) {
        let sıra = match self.sıra.get(&anahtar) {
            Some(&s) => s,
            None => {
                let s = self.anahtarlar.len();
                self.sıra.insert(anahtar, s);
                self.anahtarlar.push(anahtar);
                self.yerler.push(Vec::new());
                s
            }
        };
        self.yerler[sıra].push(yer);
    }
}

#[pyclass]
struct Çekirdek {
    atom_adları: Vec<String>,
    sol_sıraları: Vec<usize>,
    sağ_sıraları: Vec<usize>,
    birleştirici: String,
    boş: String,
    harf_adları: Vec<String>,
    harf_noları: HashMap<String, u32>,
    ses_adları: Vec<String>,
    ses_noları: HashMap<String, u32>,
    sözcük_noları: HashMap<Vec<u32>, u32>,
    sözcükler: Vec<Vec<KonumBilgisi>>,
    ayır_önbelleği: HashMap<(Vec<Konum>, Vec<Konum>, usize), Option<String>>,
    çapa_harfleri: Vec<String>,
    sanal_mı: Vec<bool>,
    sanal_ceza: f64,
    korr_satırları: Vec<Vec<(u32, u32)>>,
}

impl Çekirdek {
    fn harf_no(&mut self, harf: Option<String>) -> Option<u32> {
        let harf = harf?;
        if let Some(&no) = self.harf_noları.get(&harf) {
            return Some(no);
        }
        let no = self.harf_adları.len() as u32;
        self.harf_noları.insert(harf.clone(), no);
        self.harf_adları.push(harf);
        Some(no)
    }

    fn ses_no(&mut self, ses: &str) -> u32 {
        if let Some(&no) = self.ses_noları.get(ses) {
            return no;
        }
        let no = self.ses_adları.len() as u32;
        self.ses_noları.insert(ses.to_string(), no);
        self.ses_adları.push(ses.to_string());
        no
    }

    fn sesli_sözcük_no(&mut self, sesler: &[u32], konum_bilgileri: &Bound<'_, PyAny>) -> PyResult<u32> {
        if let Some(&no) = self.sözcük_noları.get(sesler) {
            return Ok(no);
        }
        let yazılı: Vec<&str> = sesler.iter().map(|&s| self.ses_adları[s as usize].as_str()).collect();
        let konumlar: Vec<(u64, Option<String>, Option<String>)> =
            konum_bilgileri.call1((yazılı,))?.extract()?;
        let mut bilgiler = Vec::with_capacity(konumlar.len());
        for (maske, sol, sağ) in konumlar {
            let sol = self.harf_no(sol);
            let sağ = self.harf_no(sağ);
            bilgiler.push(KonumBilgisi { maske, sol, sağ });
        }
        let no = self.sözcükler.len() as u32;
        self.sözcükler.push(bilgiler);
        self.sözcük_noları.insert(sesler.to_vec(), no);
        Ok(no)
    }

    fn bilgi(&self, konum: Konum) -> KonumBilgisi {
        self.sözcükler[konum.0 as usize][konum.1 as usize]
    }

    fn bit(&self, sıra: usize) -> u64 {
        1u64 << sıra
    }

    fn sağlar(&self, atom: Atom, bilgi: &KonumBilgisi) -> bool {
        match atom {
            Atom::Sınıf(sıra) => bilgi.maske & self.bit(sıra) != 0,
            Atom::SolHarf(harf) => bilgi.sol == Some(harf),
            Atom::SağHarf(harf) => bilgi.sağ == Some(harf),
        }
    }

    fn ayırır(&self, atom: Atom, kendi: &[KonumBilgisi], diğer: &[KonumBilgisi]) -> bool {
        kendi.iter().all(|b| self.sağlar(atom, b)) && !diğer.iter().any(|b| self.sağlar(atom, b))
    }

    fn harfleri_sırala(&self, harfler: HashSet<u32>) -> Vec<u32> {
        let mut sıralı: Vec<u32> = harfler.into_iter().collect();
        sıralı.sort_by(|a, b| self.harf_adları[*a as usize].cmp(&self.harf_adları[*b as usize]));
        sıralı
    }

    fn ikili_ad(&self, sol: &str, sağ: &str) -> String {
        format!("{}{}{}", sol, self.birleştirici, sağ)
    }

    fn bağlam_ara(&self, kendi_yerleri: &[Konum], diğer_yerleri: &[Konum], en_az_destek: usize) -> Option<String> {
        if kendi_yerleri.is_empty() || diğer_yerleri.is_empty() {
            return None;
        }
        let kendi: Vec<KonumBilgisi> = kendi_yerleri.iter().map(|&k| self.bilgi(k)).collect();
        let diğer: Vec<KonumBilgisi> = diğer_yerleri.iter().map(|&k| self.bilgi(k)).collect();

        let tüm_bitler = (1u64 << self.atom_adları.len()) - 1;
        let mut kendinde_hep = tüm_bitler;
        for b in &kendi {
            kendinde_hep &= b.maske;
        }
        let mut diğerinde_bir = 0u64;
        for b in &diğer {
            diğerinde_bir |= b.maske;
        }

        let ayıran = kendinde_hep & !diğerinde_bir;
        if ayıran != 0 {
            return Some(self.atom_adları[ayıran.trailing_zeros() as usize].clone());
        }

        let sol_sınıf: Vec<usize> = self
            .sol_sıraları
            .iter()
            .copied()
            .filter(|&s| kendinde_hep & self.bit(s) != 0)
            .collect();
        let sağ_sınıf: Vec<usize> = self
            .sağ_sıraları
            .iter()
            .copied()
            .filter(|&s| kendinde_hep & self.bit(s) != 0)
            .collect();
        let diğer_maskeleri: HashSet<u64> = diğer.iter().map(|b| b.maske).collect();
        for &sol in &sol_sınıf {
            for &sağ in &sağ_sınıf {
                let ikisi = self.bit(sol) | self.bit(sağ);
                if !diğer_maskeleri.iter().any(|&m| m & ikisi == ikisi) {
                    return Some(self.ikili_ad(&self.atom_adları[sol], &self.atom_adları[sağ]));
                }
            }
        }

        if kendi.len() < en_az_destek {
            return None;
        }

        let sol_harfler = self.harfleri_sırala(kendi.iter().filter_map(|b| b.sol).collect());
        let sağ_harfler = self.harfleri_sırala(kendi.iter().filter_map(|b| b.sağ).collect());
        let sol_özgül: Vec<Sınama> = sol_harfler
            .iter()
            .map(|&h| Sınama {
                ad: format!("{} ardında", self.harf_adları[h as usize]),
                atom: Atom::SolHarf(h),
            })
            .collect();
        let sağ_özgül: Vec<Sınama> = sağ_harfler
            .iter()
            .map(|&h| Sınama {
                ad: format!("{} önünde", self.harf_adları[h as usize]),
                atom: Atom::SağHarf(h),
            })
            .collect();
        for sınama in sol_özgül.iter().chain(sağ_özgül.iter()) {
            if self.ayırır(sınama.atom, &kendi, &diğer) {
                return Some(sınama.ad.clone());
            }
        }

        let mut sol_aday: Vec<Sınama> = sol_sınıf
            .iter()
            .map(|&s| Sınama { ad: self.atom_adları[s].clone(), atom: Atom::Sınıf(s) })
            .collect();
        for sınama in sol_özgül {
            if kendi.iter().all(|b| self.sağlar(sınama.atom, b)) {
                sol_aday.push(sınama);
            }
        }
        let mut sağ_aday: Vec<Sınama> = sağ_sınıf
            .iter()
            .map(|&s| Sınama { ad: self.atom_adları[s].clone(), atom: Atom::Sınıf(s) })
            .collect();
        for sınama in sağ_özgül {
            if kendi.iter().all(|b| self.sağlar(sınama.atom, b)) {
                sağ_aday.push(sınama);
            }
        }
        for sol in &sol_aday {
            for sağ in &sağ_aday {
                let ikisi_birden = diğer
                    .iter()
                    .any(|b| self.sağlar(sol.atom, b) && self.sağlar(sağ.atom, b));
                if !ikisi_birden {
                    return Some(self.ikili_ad(&sol.ad, &sağ.ad));
                }
            }
        }
        None
    }

    fn ayır(&mut self, kendi: &[Konum], diğer: Vec<Konum>, en_az_destek: usize) -> Option<String> {
        let anahtar = (kendi.to_vec(), diğer, en_az_destek);
        if let Some(sonuç) = self.ayır_önbelleği.get(&anahtar) {
            return sonuç.clone();
        }
        let sonuç = self.bağlam_ara(&anahtar.0, &anahtar.1, en_az_destek);
        self.ayır_önbelleği.insert(anahtar, sonuç.clone());
        sonuç
    }

    fn sırayla_ayır(
        &mut self,
        gruplar: &[(u32, Vec<Konum>)],
        varsayılan_adayı: usize,
        kısmi: bool,
        en_az_destek: usize,
    ) -> AyrımSonucu {
        let aday_sayısı = varsayılan_adayı.max(1).min(gruplar.len());
        let mut en_kötü: Option<Vec<usize>> = None;
        let mut en_iyi_kısmi: Option<(usize, Ayrım, Vec<usize>)> = None;

        for v in 0..aday_sayısı {
            let varsayılan_hedef = gruplar[v].0;
            let mut kalan: Vec<usize> = (0..gruplar.len()).filter(|&i| i != v).collect();
            let mut sonuç: Ayrım = Vec::new();
            while !kalan.is_empty() {
                let mut bulundu = false;
                for idx in 0..kalan.len() {
                    let g = kalan[idx];
                    let hedef = gruplar[g].0;
                    let mut diğer: Vec<Konum> = Vec::new();
                    for (i, &g2) in kalan.iter().enumerate() {
                        if i != idx && gruplar[g2].0 != hedef {
                            diğer.extend_from_slice(&gruplar[g2].1);
                        }
                    }
                    if varsayılan_hedef != hedef {
                        diğer.extend_from_slice(&gruplar[v].1);
                    }
                    let bağlam = if diğer.is_empty() {
                        Some(HER_YERDE.to_string())
                    } else {
                        self.ayır(&gruplar[g].1, diğer, en_az_destek)
                    };
                    if let Some(bağlam) = bağlam {
                        let öncelik = sonuç.len();
                        sonuç.push((g, bağlam, öncelik));
                        kalan.remove(idx);
                        bulundu = true;
                        break;
                    }
                }
                if !bulundu {
                    break;
                }
            }
            if kalan.is_empty() {
                let öncelik = sonuç.len();
                sonuç.push((v, HER_YERDE.to_string(), öncelik));
                return AyrımSonucu::Tam(sonuç);
            }
            if en_kötü.as_ref().map_or(true, |e| kalan.len() < e.len()) {
                en_kötü = Some(kalan.clone());
            }
            let takılan_konum: usize = kalan.iter().map(|&g| gruplar[g].1.len()).sum();
            if en_iyi_kısmi.as_ref().map_or(true, |e| takılan_konum < e.0) {
                let öncelik = sonuç.len();
                sonuç.push((v, HER_YERDE.to_string(), öncelik));
                en_iyi_kısmi = Some((takılan_konum, sonuç, kalan.clone()));
            }
        }
        if kısmi {
            let (_, sonuç, takılan) = en_iyi_kısmi.unwrap();
            return AyrımSonucu::Kısmi(sonuç, takılan);
        }
        AyrımSonucu::Yok(en_kötü.unwrap_or_default())
    }

    fn katmanı_oku(
        &mut self,
        sözcükler: &[Vec<usize>],
        zincirler: &Bound<'_, PyList>,
        j: usize,
        serbest: &HashSet<usize>,
    ) -> PyResult<(Vec<Vec<u32>>, Vec<Vec<Sütun>>)> {
        let mut önceki_biçimler = Vec::with_capacity(sözcükler.len());
        let mut sütunlar = Vec::with_capacity(sözcükler.len());
        for (k, sıra) in sözcükler.iter().enumerate() {
            let zincir_haritası = zincirler.get_item(k)?.cast_into::<PyDict>()?;
            let mut biçim = Vec::new();
            let mut sözcük_sütunları = Vec::new();
            for &s in sıra {
                let zincir = zincir_haritası
                    .get_item(s)?
                    .ok_or_else(|| PyValueError::new_err("sütunun zinciri yok"))?
                    .cast_into::<PyList>()?;
                let önceki = zincir.get_item(j - 1)?.cast_into::<PyString>()?;
                let önceki = önceki.to_str()?;
                if önceki == self.boş {
                    continue;
                }
                let şimdiki = zincir.get_item(j)?.cast_into::<PyString>()?;
                let kimlik = zincir.as_ptr() as usize;
                let şimdiki = self.ses_no(şimdiki.to_str()?);
                sözcük_sütunları.push(Sütun {
                    önceki_sıra: biçim.len(),
                    sütun: s,
                    şimdiki,
                    kimlik,
                    serbest: serbest.contains(&kimlik),
                });
                biçim.push(self.ses_no(önceki));
            }
            önceki_biçimler.push(biçim);
            sütunlar.push(sözcük_sütunları);
        }
        Ok((önceki_biçimler, sütunlar))
    }
}

#[pymethods]
impl Çekirdek {
    #[new]
    fn yeni(
        atom_adları: Vec<String>,
        sol_sıraları: Vec<usize>,
        sağ_sıraları: Vec<usize>,
        birleştirici: String,
        boş: String,
    ) -> PyResult<Self> {
        if atom_adları.len() > 63 {
            return Err(PyValueError::new_err("en çok 63 bağlam atomu"));
        }
        Ok(Çekirdek {
            atom_adları,
            sol_sıraları,
            sağ_sıraları,
            birleştirici,
            boş,
            harf_adları: Vec::new(),
            harf_noları: HashMap::new(),
            ses_adları: Vec::new(),
            ses_noları: HashMap::new(),
            sözcük_noları: HashMap::new(),
            sözcükler: Vec::new(),
            ayır_önbelleği: HashMap::new(),
            çapa_harfleri: Vec::new(),
            sanal_mı: Vec::new(),
            sanal_ceza: 0.0,
            korr_satırları: Vec::new(),
        })
    }

    fn çapa_harflerini_kur(&mut self, harfler: Vec<String>, sanal_mı: Vec<bool>, sanal_ceza: f64) {
        self.çapa_harfleri = harfler;
        self.sanal_mı = sanal_mı;
        self.sanal_ceza = sanal_ceza;
        self.korr_satırları.clear();
    }

    fn sözcük_no(&mut self, sözcük: Vec<String>, konum_bilgileri: &Bound<'_, PyAny>) -> PyResult<u32> {
        let sesler: Vec<u32> = sözcük.iter().map(|s| self.ses_no(s)).collect();
        self.sesli_sözcük_no(&sesler, konum_bilgileri)
    }

    fn sıralı_ayır(
        &mut self,
        gruplar: Vec<(u32, Vec<Konum>)>,
        varsayılan_adayı: usize,
        kısmi: bool,
        en_az_destek: usize,
    ) -> (u8, Ayrım, Vec<usize>) {
        match self.sırayla_ayır(&gruplar, varsayılan_adayı, kısmi, en_az_destek) {
            AyrımSonucu::Tam(ayrım) => (0, ayrım, Vec::new()),
            AyrımSonucu::Kısmi(ayrım, takılan) => (1, ayrım, takılan),
            AyrımSonucu::Yok(takılan) => (2, Vec::new(), takılan),
        }
    }

    fn katman_öğren(
        &mut self,
        sözcükler: Vec<Vec<usize>>,
        zincirler: &Bound<'_, PyList>,
        j: usize,
        serbest: HashSet<usize>,
        en_az_destek: usize,
        konum_bilgileri: &Bound<'_, PyAny>,
    ) -> PyResult<(Vec<Kural>, Vec<Çakışma>)> {
        let (önceki_biçimler, sütunlar) = self.katmanı_oku(&sözcükler, zincirler, j, &serbest)?;

        let mut öbekler: HashMap<u32, Öbek> = HashMap::new();
        let mut sütun_yeri: HashMap<(usize, usize), usize> = HashMap::new();
        for (k, sözcük_sütunları) in sütunlar.iter().enumerate() {
            for sütun in sözcük_sütunları {
                if sütun.serbest {
                    continue;
                }
                let i = sütun.önceki_sıra;
                let x = önceki_biçimler[k][i];
                öbekler
                    .entry(x)
                    .or_insert_with(Öbek::yeni)
                    .ekle((sütun.şimdiki, sütun.kimlik), (k, i));
                sütun_yeri.insert((k, i), sütun.sütun);
            }
        }

        let mut kaynaklar: Vec<u32> = öbekler.keys().copied().collect();
        kaynaklar.sort_by(|a, b| self.ses_adları[*a as usize].cmp(&self.ses_adları[*b as usize]));

        let mut kurallar: Vec<(u32, u32, String, usize)> = Vec::new();
        let mut kural_sırası: HashMap<(u32, u32, String), usize> = HashMap::new();
        let mut çakışmalar: Vec<Çakışma> = Vec::new();
        let mut sözcük_noları: Vec<Option<u32>> = vec![None; önceki_biçimler.len()];

        for x in kaynaklar {
            let öbek = &öbekler[&x];
            let mut hedefler: Vec<u32> = öbek.anahtarlar.iter().map(|a| a.0).collect();
            hedefler.sort_unstable();
            hedefler.dedup();
            if hedefler.len() == 1 {
                let y = hedefler[0];
                if y != x {
                    kural_sırası.insert((x, y, HER_YERDE.to_string()), kurallar.len());
                    kurallar.push((x, y, HER_YERDE.to_string(), 0));
                }
                continue;
            }

            let mut boy: HashMap<u32, usize> = HashMap::new();
            for (a, yy) in öbek.anahtarlar.iter().zip(öbek.yerler.iter()) {
                *boy.entry(a.0).or_insert(0) += yy.len();
            }
            let mut sıralı: Vec<usize> = (0..öbek.anahtarlar.len()).collect();
            sıralı.sort_by(|&a, &b| {
                let (ya, yb) = (öbek.anahtarlar[a].0, öbek.anahtarlar[b].0);
                boy[&yb]
                    .cmp(&boy[&ya])
                    .then_with(|| self.ses_adları[ya as usize].cmp(&self.ses_adları[yb as usize]))
                    .then_with(|| öbek.yerler[b].len().cmp(&öbek.yerler[a].len()))
            });

            let mut gruplar: Vec<(u32, Vec<Konum>)> = Vec::with_capacity(sıralı.len());
            for &a in &sıralı {
                let mut yerler = Vec::with_capacity(öbek.yerler[a].len());
                for &(k, i) in &öbek.yerler[a] {
                    let no = match sözcük_noları[k] {
                        Some(no) => no,
                        None => {
                            let no = self.sesli_sözcük_no(&önceki_biçimler[k], konum_bilgileri)?;
                            sözcük_noları[k] = Some(no);
                            no
                        }
                    };
                    yerler.push((no, i as u32));
                }
                gruplar.push((öbek.anahtarlar[a].0, yerler));
            }

            let (ayrım, takılan) = match self.sırayla_ayır(&gruplar, 6, true, en_az_destek) {
                AyrımSonucu::Kısmi(ayrım, takılan) => (ayrım, takılan),
                AyrımSonucu::Tam(ayrım) => (ayrım, Vec::new()),
                AyrımSonucu::Yok(_) => unreachable!(),
            };

            if !takılan.is_empty() {
                let anahtar_adı = |a: (u32, usize)| (self.ses_adları[a.0 as usize].clone(), a.1);
                let takılan_anahtarlar = takılan
                    .iter()
                    .map(|&g| anahtar_adı(öbek.anahtarlar[sıralı[g]]))
                    .collect();
                let yerler = öbek
                    .anahtarlar
                    .iter()
                    .zip(öbek.yerler.iter())
                    .map(|(&a, yy)| (anahtar_adı(a), yy.iter().map(|&(k, i)| (k, sütun_yeri[&(k, i)])).collect()))
                    .collect();
                çakışmalar.push((self.ses_adları[x as usize].clone(), takılan_anahtarlar, yerler));
            }

            for (g, bağlam, öncelik) in ayrım {
                let y = öbek.anahtarlar[sıralı[g]].0;
                if y == x && bağlam == HER_YERDE {
                    continue;
                }
                let anahtar = (x, y, bağlam.clone());
                match kural_sırası.get(&anahtar) {
                    Some(&s) => kurallar[s].3 = kurallar[s].3.min(öncelik),
                    None => {
                        kural_sırası.insert(anahtar, kurallar.len());
                        kurallar.push((x, y, bağlam, öncelik));
                    }
                }
            }
        }

        let kurallar = kurallar
            .into_iter()
            .map(|(x, y, b, o)| (self.ses_adları[x as usize].clone(), self.ses_adları[y as usize].clone(), b, o))
            .collect();
        Ok((kurallar, çakışmalar))
    }

    fn korr_ekle(&mut self, no: usize, satır: Vec<(u32, u32)>) -> PyResult<()> {
        if no != self.korr_satırları.len() {
            return Err(PyValueError::new_err("karşılık numarası sırasız"));
        }
        self.korr_satırları.push(satır);
        Ok(())
    }

    fn çapa_bul(&self, korr_noları: Vec<usize>, sayılar: Vec<u64>, en_uzun_yol: u32) -> Option<usize> {
        let mut en_iyi: Option<usize> = None;
        let mut en_puan = 0.0f64;
        for p in 0..self.çapa_harfleri.len() {
            let mut puan = 0.0f64;
            let mut uygun = true;
            for (k, &no) in korr_noları.iter().enumerate() {
                let (ençok, toplam) = self.korr_satırları[no][p];
                if ençok > en_uzun_yol {
                    uygun = false;
                    break;
                }
                puan += (sayılar[k] * toplam as u64) as f64;
            }
            if self.sanal_mı[p] {
                puan += self.sanal_ceza;
            }
            if !uygun {
                continue;
            }
            let daha_iyi = match en_iyi {
                None => true,
                Some(e) => puan < en_puan || (puan == en_puan && self.çapa_harfleri[p] < self.çapa_harfleri[e]),
            };
            if daha_iyi {
                en_iyi = Some(p);
                en_puan = puan;
            }
        }
        en_iyi
    }
}

#[pymodule]
fn cekirdek(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<Çekirdek>()?;
    Ok(())
}
