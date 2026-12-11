"""Banc simulé — modèle d'arrêt des ions dans le silicium, écrit sans aucune table ni aucun code de la chaîne.

Au-dessus de 1 MeV/u (formules du consultant analyste, CONSULTANT_analyse_fable_2026-10-24.md, § 5) :
    S = K (Z₂/A₂) (Z₁ γ)² / β² · L,   L = L₀ − C/Z₂ + L₂
    L₀ = ½ ln(2 m_e c² β² γ_L² T_max / I²) − β²  (I = 173 eV, densité négligée)
    C : couches de Barkas–Berger 1964, gelées à leur valeur en η = βγ_L = 0,13 en dessous
    L₂ : terme de Bloch (Bichsel), y = α/β
    γ = 1 − exp(−130 β Z₁^(−2/3))  (charge effective de Pierce–Blann 1968)
Sous 1 MeV/u (approximation déclarée) : S(T) = S_p(T) × r(T), où S_p a la forme d'Andersen–Ziegler des protons (pic de
Bragg vers 60 keV/u, constantes recalculées ici) et r le rapport ion/proton à vitesse égale : (γZ)² à 1 MeV/u, rapport de
Lindhard–Scharff Z₁^(7/6)(1+Z₂^(2/3))^(3/2)/(Z₁^(2/3)+Z₂^(2/3))^(3/2) sous 25 keV/u, interpolé en logarithme entre les deux.
Ces deux limites sont physiques ; aucune constante n'est ajustée sur CATIMA.
Écart à CATIMA attendu : quelques % au-dessus de 1 MeV/u (≤ 8 % pour Xe entre 20 et 50 MeV/u) ; plus sous 1 MeV/u.
Parcours : R(E) = ∫ dE / S sur une grille logarithmique ; énergie(R) par interpolation inverse."""
import numpy as np

RHO_SI = 2.3296                        # g/cm³
UM_G = RHO_SI * 1e-4                   # 1 µm de Si en g/cm²
K_BETHE = 0.307075                     # MeV cm²/mol
Z2, A2, I_EV = 14, 28.0855, 173.0
ME = 0.51099895                        # MeV
MU = 931.49410                         # MeV, unité de masse atomique
ALPHA = 1 / 137.035999
E_RACCORD = 1.0                        # MeV/u
T_LS = 0.025                           # MeV/u : sous cette vitesse, rapport ion/proton de Lindhard–Scharff


def _cinematique(T):
    g = 1 + T / MU; b2 = 1 - 1 / g ** 2
    return g, b2


def charge_pb(Z, T):
    """Charge effective relative de Pierce–Blann."""
    _, b2 = _cinematique(T)
    return 1 - np.exp(-130 * np.sqrt(b2) * Z ** (-2 / 3))


def l_bethe(T, A):
    g, b2 = _cinematique(T); M = A * MU
    tmax = 2 * ME * b2 * g ** 2 / (1 + 2 * g * ME / M + (ME / M) ** 2)
    l0 = 0.5 * np.log(2 * ME * b2 * g ** 2 * tmax / (I_EV * 1e-6) ** 2) - b2
    eta = np.maximum(np.sqrt(b2) * g, 0.13)                                  # couches gelées sous η = 0,13
    C = ((0.422377 * eta ** -2 + 0.0304043 * eta ** -4 - 0.00038106 * eta ** -6) * 1e-6 * I_EV ** 2
         + (3.858019 * eta ** -2 - 0.1667989 * eta ** -4 + 0.00157955 * eta ** -6) * 1e-9 * I_EV ** 3)
    y = ALPHA / np.sqrt(b2)
    l2 = -y ** 2 * (1.20206 - y ** 2 * (1.042 - 0.8549 * y ** 2 + 0.343 * y ** 4))
    return l0 - C / Z2 + l2


def s_haute(Z, A, T):
    """MeV cm²/g, au-dessus de 1 MeV/u."""
    _, b2 = _cinematique(T)
    return K_BETHE * Z2 / A2 * (Z * charge_pb(Z, T)) ** 2 / b2 * l_bethe(T, A)


# protons sous 1 MeV/u : forme d'Andersen–Ziegler, S = 1/(1/S_bas + 1/S_haut), maximum ≈ 530 MeV cm²/g vers 60 keV
_A3 = K_BETHE * Z2 / A2 * MU / 2; _A5 = 2 * ME * 2 / MU / (I_EV * 1e-6); _A2, _A4 = 4900.0, 0.03


def s_proton_bas(T):
    T = np.maximum(np.asarray(T, float), 1e-6)
    return 1 / (1 / (_A2 * T ** 0.45) + 1 / ((_A3 / T) * np.log(1 + _A4 / T + _A5 * T)))


def s_ion(Z, A, E):
    """Pouvoir d'arrêt (MeV/µm) d'un ion (Z, A) d'énergie totale E (MeV) dans Si."""
    T = np.maximum(np.asarray(E, float), 1e-9) / A
    haut = s_haute(Z, A, np.maximum(T, E_RACCORD))
    # rapport ion/proton à vitesse égale : (γ Z)² de Pierce–Blann à 1 MeV/u, rapport de Lindhard–Scharff (∝ Z₁^(7/6)) sous
    # 25 keV/u, interpolation de son logarithme entre les deux ; raccord continu à 1 MeV/u
    r_haut = s_haute(Z, A, E_RACCORD) / s_proton_bas(E_RACCORD)
    r_ls = Z ** (7 / 6) * (1 + Z2 ** (2 / 3)) ** 1.5 / (Z ** (2 / 3) + Z2 ** (2 / 3)) ** 1.5
    f = np.clip(np.log(T / T_LS) / np.log(E_RACCORD / T_LS), 0, 1)
    bas = s_proton_bas(T) * np.exp((1 - f) * np.log(r_ls) + f * np.log(r_haut))
    return np.where(T >= E_RACCORD, haut, bas) * UM_G


class Ion:
    """Tables parcours–énergie d'un ion, calculées une fois."""
    def __init__(self, Z, A, Emax_par_u=200.0):
        self.Z, self.A = Z, A
        E = np.geomspace(1e-4 * A, Emax_par_u * A, 5000)
        S = s_ion(Z, A, E)
        dR = np.diff(E) / (0.5 * (S[1:] + S[:-1]))
        R0 = E[0] / S[0] * 0.5
        self.lE = np.log(E); self.lR = np.log(R0 + np.r_[0.0, np.cumsum(dR)])

    def parcours(self, E):
        return np.exp(np.interp(np.log(np.maximum(E, 1e-9)), self.lE, self.lR))

    def energie(self, R):
        return np.exp(np.interp(np.log(np.maximum(R, 1e-9)), self.lR, self.lE))

    def residuelle(self, E, d):
        """Énergie à la sortie d'une épaisseur d (µm) ; 0 si l'ion s'y arrête."""
        R = self.parcours(E)
        return np.where(R > d, self.energie(np.maximum(R - d, 1e-9)), 0.0)
