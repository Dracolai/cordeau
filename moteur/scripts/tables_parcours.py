"""Tables de parcours des ions dans le silicium (bibliothèque CATIMA, GSI).
Nécessite : pip install pycatima. Sortie : cache/tables_si.npz (les autres scripts n'ont pas besoin de pycatima)."""
import numpy as np
import pycatima as catima

RHO_SI = 2.321  # g/cm³
si = catima.Material([[0, 14, 1]])
si.density(RHO_SI)
T = np.array(catima.get_energy_table())  # MeV/u
garde = (T >= 0.01) & (T <= 300)
tables = {}
for Z in range(1, 61):
    As = range(max(1, Z), int(2.7 * Z) + 5) if Z <= 24 else range(int(1.8 * Z) - 2, int(2.6 * Z) + 5)
    for A in As:
        p = catima.Projectile(float(A), Z)
        R_gcm2 = np.array(catima.get_data(p, si)[0])
        tables[f'{Z}_{A}'] = np.c_[T[garde] * A, R_gcm2[garde] / RHO_SI * 1e4]  # (E en MeV, parcours en µm)
# particules légères de charge 1 (masses en u) : muon, pion, kaon
for nom, masse in [('mu', 0.1134289), ('pi', 0.1498348), ('K', 0.5300837)]:
    p = catima.Projectile(masse, 1)
    R_gcm2 = np.array(catima.get_data(p, si)[0])
    tables[f'1_{nom}'] = np.c_[T[garde] * masse, R_gcm2[garde] / RHO_SI * 1e4]
np.savez_compressed('cache/tables_si.npz', **tables)
print(len(tables), 'isotopes tabulés')
