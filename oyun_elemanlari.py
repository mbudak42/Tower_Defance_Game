import math
from abc import ABC, abstractmethod

# --- DÜŞMAN SINIFLARI ---
class Dusman(ABC):
    """Tüm düşman türleri için soyut temel sınıf."""
    def __init__(self, ad, can, hiz, zirh, odul, hasar_miktari, ucan=False):
        self._ad = ad
        self.__can = float(can)
        self.__max_can = float(can)
        self.__hiz = float(hiz)
        self.__orijinal_hiz = float(hiz)
        self.__zirh = int(zirh)
        self.__odul = int(odul)
        self.__hasar_miktari = int(hasar_miktari) 
        self.__ucan = ucan 
        
        self.yavaslama_suresi = 0
        self.hedef_nokta_index = 1

    # Getter ve Setterlar (Kapsülleme)
    @property
    def can(self):
        return self.__can

    @can.setter
    def can(self, deger):
        self.__can = max(0, deger) # Can 0'ın altına düşemez

    @property
    def hiz(self):
        return self.__hiz
    
    @property
    def ucan(self):
        return self.__ucan
        
    @property
    def zirh(self):
        return self.__zirh

    @property
    def odul(self):
        return self.__odul
        
    @property
    def hasar_miktari(self):
        return self.__hasar_miktari

    @property
    def max_can(self):
        return self.__max_can
    
    @property
    def ad(self):
        return self._ad

    def yavaslat(self, oran, sure):
        self.__hiz = self.__orijinal_hiz * (1 - oran)
        self.yavaslama_suresi = sure

    def guncelle(self, dt):
        if self.yavaslama_suresi > 0:
            self.yavaslama_suresi -= dt
            if self.yavaslama_suresi <= 0:
                self.__hiz = self.__orijinal_hiz

# --- YENİ DÜŞMAN SINIFLARI ---
class Goblin(Dusman):
    def __init__(self, id_no):
        super().__init__(f"Goblin-{id_no}", can=50, hiz=50, zirh=0, odul=10, hasar_miktari=5, ucan=False)

class Sovalye(Dusman):
    def __init__(self, id_no):
        super().__init__(f"Sovalye-{id_no}", can=75, hiz=25, zirh=30, odul=20, hasar_miktari=10, ucan=False)

class Ejderha(Dusman):
    def __init__(self, id_no):
        super().__init__(f"Ejderha-{id_no}", can=50, hiz=75, zirh=0, odul=15, hasar_miktari=5, ucan=True)


# --- KULE SINIFLARI ---
class Kule(ABC):
    """Tüm kule türleri için soyut temel sınıf."""
    def __init__(self, ad, hasar, menzil, atis_hizi, maliyet):
        self.ad = ad
        self.hasar = hasar
        self.menzil = menzil
        self.atis_hizi = atis_hizi
        self.maliyet = maliyet
        self.bekleme_suresi = 0

    @abstractmethod
    def ates_et(self, dusmanlar, zaman_delta):
        pass
    
    def menzildekileri_bul(self, dusmanlar_listesi, kule_x, kule_y, dusman_koordinatlari):
        menzildekiler = []
        for dusman in dusmanlar_listesi:
            if dusman in dusman_koordinatlari:
                dx, dy = dusman_koordinatlari[dusman]
                mesafe = math.sqrt((dx - kule_x)**2 + (dy - kule_y)**2)
                if mesafe <= self.menzil:
                    menzildekiler.append((dusman, mesafe))
        return menzildekiler

# --- YENİ KULE SINIFLARI ---

class TaretKulesi(Kule):
    def __init__(self):
        super().__init__("Taret Kulesi", hasar=10, menzil=100, atis_hizi=1.0, maliyet=50)

    def ates_et(self, hedef, log_fonksiyonu):
        carpan = 1.0
        if isinstance(hedef, Sovalye):
            carpan = 0.5 

        zirh_etkisi = 1 - (hedef.zirh / (hedef.zirh + 100.0))
        net_hasar = self.hasar * carpan * zirh_etkisi
        
        hedef.can -= net_hasar
        log_fonksiyonu(f"{self.ad}, {hedef.ad}'a ateş etti. Hasar: {net_hasar:.2f}")

class DondurmaKulesi(Kule):
    def __init__(self):
        super().__init__("Dondurma Kulesi", hasar=15, menzil=100, atis_hizi=2.0, maliyet=70)

    def ates_et(self, hedef, log_fonksiyonu):
        zirh_etkisi = 1 - (hedef.zirh / (hedef.zirh + 100.0))
        net_hasar = self.hasar * zirh_etkisi
        hedef.can -= net_hasar
        
        hedef.yavaslat(0.50, 3.0)
        log_fonksiyonu(f"{self.ad}, {hedef.ad}'a soğuk vurdu. Yavaşlatıldı.")

class SahiKulesi(Kule):
    def __init__(self):
        super().__init__("Şahi Kulesi", hasar=20, menzil=120, atis_hizi=3.0, maliyet=75)

    def ates_et(self, ana_hedef, tum_dusmanlar, koordinatlar, log_fonksiyonu):
        etki_yaricapi = 50 
        
        if isinstance(ana_hedef, Ejderha): 
            return 

        merkez_x, merkez_y = koordinatlar[ana_hedef]
        vurdugu_dusmanlar = []
        
        for d in tum_dusmanlar:
            if isinstance(d, Ejderha): continue 
            
            dx, dy = koordinatlar[d]
            mesafe = math.sqrt((dx - merkez_x)**2 + (dy - merkez_y)**2)
            
            if mesafe <= etki_yaricapi:
                zirh_etkisi = 1 - (d.zirh / (d.zirh + 100.0))
                net_hasar = self.hasar * zirh_etkisi
                d.can -= net_hasar
                vurdugu_dusmanlar.append(d.ad)

        log_fonksiyonu(f"{self.ad} ateşledi! Etkilenenler: {', '.join(vurdugu_dusmanlar)}")