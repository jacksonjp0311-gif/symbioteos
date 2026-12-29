# Optional Local Foldseek Atlas Setup (`Organ 116`)

SymbioteOS ships **100% MIT-licensed and database-free** (`0 bytes` of external protein databases or GPL binaries inside Git).

`Organ116_StructuralProteomicsFoldLab` operates in **two cleanly separated tiers** (both at `0.0 MB` extra GPU VRAM):

- **Tier 1 (Always Active Out-of-the-Box, Zero DB Required):** Native pure-CPU 3D protein geometry on Windows, macOS, and Linux: PDB/mmCIF coordinate & Ramachandran/steric-clash auditing, exact reflection-safe Kabsch SVD RMSD, Zhang-Skolnick `TM-score`, superposition-free `LDDT`, `Organ 109` `SO(3)` allosteric hinge holonomy, and `Organ 108` Simplicial Hodge rigidity (`lambda_2`) & binding-pocket cavity detection (`beta_1`).
- **Tier 2 (Dormant Until Configured, External GPL-3.0 Tool):** Optional subprocess bridge to [`steineggerlab/foldseek`](https://github.com/steineggerlab/foldseek) (GNU GPL-3.0) searching locally downloaded structural databases (`PDB`, `Alphafold/Swiss-Prot`, `Alphafold/Proteome`, and `ProstT5` sequence-to-3Di).

SymbioteOS boots cleanly and passes 100% of tests **without** Foldseek installed. When Tier 2 is unconfigured, `Organ 116` simply reports `DORMANT_OPTIONAL_DB_NOT_INSTALLED`.

---

## Curated Local Databases (Recommended Consumer Laptop Stack: `~15-20 GB`)

| Database | Contents | Compressed Download | Search RAM |
| :--- | :--- | :---: | :---: |
| `PDB` | All experimentally solved RCSB Protein Data Bank structures (~220K+) | `~2.2 GB` | `< 2 GB` |
| `Alphafold/Swiss-Prot` | ~540K high-confidence curated AlphaFold models | `~1.5 GB` | `< 2 GB` |
| `Alphafold/Proteome` | Model organism reference proteomes (Human, mouse, yeast, E. coli) | `~1.7 GB` | `< 2 GB` |
| `ProstT5` | Sequence-to-3Di neural weights (search 3D folds from raw 1D FASTA on CPU) | `~1-2.6 GB` | `~2-4 GB` |

*(Skip `Alphafold/UniProt50` (`114 GB` / `151 GB` RAM) and full `Alphafold/UniProt` (`458 GB`) on consumer machines; those require cluster RAM.)*

---

## Quick Setup (Outside the Git Repo)

Default local database location:
- **Windows:** `%LOCALAPPDATA%\SymbioteOS\foldseek_db`
- **Linux / macOS:** `~/.local/share/symbioteos/foldseek_db`
- Override anywhere via `SYMBIOTE_FOLDSEEK_DB_DIR`.

### Option A: Automated Helper Script (Check First, Then Opt-In Install)

```bash
# 1. Read-only check (downloads nothing):
python scripts/setup_foldseek_local.py

# 2. Download curated PDB + Swiss-Prot + ProstT5 atlas into local app-data folder:
python scripts/setup_foldseek_local.py --install --dbs pdb swissprot prostt5
```

### Option B: Linux / macOS Native CLI

```bash
# Install Foldseek binary (example: Linux AVX2)
wget https://mmseqs.com/foldseek/foldseek-linux-avx2.tar.gz
tar xvzf foldseek-linux-avx2.tar.gz
export PATH="$(pwd)/foldseek/bin:$PATH"

# Download databases into ~/.local/share/symbioteos/foldseek_db
mkdir -p ~/.local/share/symbioteos/foldseek_db/{pdb,swissprot,prostt5}
foldseek databases PDB ~/.local/share/symbioteos/foldseek_db/pdb/pdb /tmp/fs_tmp
foldseek databases Alphafold/Swiss-Prot ~/.local/share/symbioteos/foldseek_db/swissprot/swissprot /tmp/fs_tmp
foldseek databases ProstT5 ~/.local/share/symbioteos/foldseek_db/prostt5 /tmp/fs_tmp
```

### Option C: Windows via WSL2 or Docker

Foldseek ships official Linux and macOS binaries (no native Windows `.exe`). On Windows, install a lightweight WSL2 Ubuntu distro (`wsl --install -d Ubuntu`) or use Docker (`ghcr.io/steineggerlab/foldseek:master`), then run `python scripts/setup_foldseek_local.py --install --dbs pdb swissprot prostt5` to auto-wire `foldseek_runner.json` cleanly.

### Verify Inside SymbioteOS

Ask SymbioteOS or invoke:
```json
{"action": "foldseek_status"}
```
on `Organ116_StructuralProteomicsFoldLab`. Once databases are detected, `tier2_foldseek_bridge` flips automatically from `DORMANT_OPTIONAL_DB_NOT_INSTALLED` to `ONLINE`.
