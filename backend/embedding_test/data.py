"""Chargement strict, traçabilité et contrôle de séparation train/test."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def load_split(folder, stem, labels, split):
    x = np.load(folder / stem, allow_pickle=False)
    df = pd.read_csv(folder / labels, dtype={'person_id': str, 'filename': str, 'split': str})
    require(x.ndim == 2 and x.shape[1] == 512 and len(x) > 0, f'{stem}: shape (N,512) non vide requise')
    require(np.issubdtype(x.dtype, np.floating), f'{stem}: dtype flottant requis')
    require(np.isfinite(x).all(), f'{stem}: NaN/Inf détecté')
    require(np.all(np.linalg.norm(x.astype(np.float64), axis=1) > 1e-12), f'{stem}: vecteur nul')
    require({'index','person_id','filename','split'} <= set(df.columns), f'{labels}: colonnes manquantes')
    require(len(df) == len(x), f'{labels}: nombre de lignes incompatible')
    require(np.array_equal(df['index'].to_numpy(), np.arange(len(x))), f'{labels}: index non aligné')
    for c in ('person_id','filename','split'):
        require(df[c].notna().all() and df[c].str.strip().ne('').all(), f'{labels}: {c} manquant')
    require(df['split'].eq(split).all(), f'{labels}: split incorrect')
    require(not df.duplicated(['person_id','filename']).any(), f'{labels}: fichier répété')
    require(not df.person_id.isin(['inconnu','unknown']).any(), 'Identité réservée')
    return x, df[['index','person_id','filename','split']].copy()


def load(folder=BASE/'embeddings'):
    x, en = load_split(folder, 'embeddings.npy', 'labels.csv', 'enroll')
    t, te = load_split(folder, 'test_embeddings.npy', 'test_labels.csv', 'test')
    require(set(en.person_id) == set(te.person_id) and en.person_id.nunique() >= 2, 'Identités train/test incompatibles')
    require(not set(zip(en.person_id,en.filename)) & set(zip(te.person_id,te.filename)), 'Fuite: même fichier train/test')
    require(not set(map(bytes, np.ascontiguousarray(x.astype(np.float64)))) & set(map(bytes, np.ascontiguousarray(t.astype(np.float64)))), 'Fuite: vecteur identique train/test')
    return x, en, t, te


def unit(x):
    x = np.asarray(x, dtype=np.float64)
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def audit(x, en, t, te, folder, out):
    norm_x = np.linalg.norm(x.astype(np.float64), axis=1)
    norm_t = np.linalg.norm(t.astype(np.float64), axis=1)
    sim = unit(t) @ unit(x).T
    params_path = folder / 'params.json'
    params = json.loads(params_path.read_text(encoding='utf-8')) if params_path.exists() else {}
    cutoff = float(params.get('dup_cosine', .98))
    require(0 < cutoff <= 1, 'dup_cosine invalide')
    rows = []
    for i in range(len(t)):
        j = int(np.argmax(sim[i]))
        rows.append({'test_file':te.filename.iloc[i], 'test_id':te.person_id.iloc[i], 'enroll_file':en.filename.iloc[j], 'enroll_id':en.person_id.iloc[j], 'cosine_similarity':float(sim[i,j]), 'near_duplicate':bool(sim[i,j]>cutoff)})
    pd.DataFrame(rows).to_csv(out/'cross_split_nearest.csv', index=False)
    counts = pd.concat([en.person_id.value_counts().rename('enroll'),te.person_id.value_counts().rename('test')],axis=1).sort_index()
    counts.index.name='person_id'; counts.to_csv(out/'dataset_counts.csv')
    # Contrôle des fichiers source si le dataset d'origine est disponible.
    hashes = {'enroll':set(),'test':set()}; missing=0
    for df in (en,te):
        for row in df.itertuples(index=False):
            path = folder.parent/'dataset'/'processed'/row.person_id/row.filename
            if path.is_file(): hashes[row.split].add(sha256(path))
            else: missing+=1
    overlap = len(hashes['enroll'] & hashes['test'])
    require(overlap == 0, 'Fuite: contenu photo identique entre splits')
    manifest = {f:sha256(folder/f) for f in ('embeddings.npy','labels.csv','test_embeddings.npy','test_labels.csv')}
    if params_path.exists(): manifest['params.json']=sha256(params_path)
    result={'enrollment_count':len(x),'test_count':len(t),'identities':len(counts),'dimension':512,'enroll_dtype':str(x.dtype),'test_dtype':str(t.dtype),'enroll_norm_range':[float(norm_x.min()),float(norm_x.max())],'test_norm_range':[float(norm_t.min()),float(norm_t.max())],'unit_norm_ok':bool(np.allclose(norm_x,1,atol=1e-4) and np.allclose(norm_t,1,atol=1e-4)),'near_duplicate_threshold':cutoff,'cross_split_max_similarity':float(sim.max()),'cross_split_near_duplicate_pairs':int((sim>cutoff).sum()),'source_photos_missing':missing,'source_photo_hash_overlap':overlap,'manifest_sha256':manifest,'params':params}
    (out/'data_audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    return result
