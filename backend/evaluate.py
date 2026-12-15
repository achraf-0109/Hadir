"""Point d'entrée: python -m embedding_qa.run depuis backend."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import sys
import numpy as np
import pandas as pd
import matplotlib
from embedding_test.data import BASE, load, audit, sha256
from embedding_test.evaluation import evaluate
from embedding_test.benchmark import benchmark
from embedding_test.plots import plots
from scripts.recognize import build_library, DEFAULT_THRESHOLD

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--threshold',type=float,default=DEFAULT_THRESHOLD)
    ap.add_argument('--emb-dir',type=Path,default=BASE/'embeddings')
    ap.add_argument('--out',type=Path)
    ap.add_argument('--repeats',type=int,default=100)
    ap.add_argument('--strict',action='store_true',help='Retour 1 si les critères hors ligne échouent')
    args=ap.parse_args()
    if not 0<args.threshold<=2 or not 1<=args.repeats<=10000: ap.error('threshold dans ]0,2], repeats dans [1,10000]')
    folder=args.emb_dir.resolve(); out=(args.out or BASE/'reports'/'embedding_qa'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')).resolve()
    if out.exists() and any(out.iterdir()): ap.error('dossier de sortie non vide: choisir un autre dossier')
    x,en,t,te=load(folder); out.mkdir(parents=True,exist_ok=True)
    data=audit(x,en,t,te,folder,out); result,figdata=evaluate(x,en,t,te,args.threshold,out)
    ids,C=build_library(x,en.person_id.to_numpy()); result['comparison_benchmark']=benchmark(t,ids,C,args.threshold,args.repeats,out)
    plots(out,args.threshold,*figdata)
    result['dataset']=data; result['environment']={'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__,'recognize_sha256':sha256(BASE/'scripts'/'recognize.py'),'timestamp_utc':datetime.now(timezone.utc).isoformat()}
    h=result['held_out']; checks=[('Data / normes unitaires',data['unit_norm_ok']),('Absence de quasi-doublons cross-split au seuil du projet',data['cross_split_near_duplicate_pairs']==0),('Accuracy test >= 90%',h['accuracy']['rate']>=.9),('FRR test < 5%',h['frr_operational']['rate']<.05),('FAR simulé test < 5%',h['far_simulated']['rate']<.05)]
    result['criteria']={k:('PASS' if v else 'FAIL') for k,v in checks}; result['not_tested']=['FAR réel','MTCNN + FaceNet latency','liveness / spoofing','validation indépendante par séance']
    (out/'metrics.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    lines=['# HADIR — Évaluation hors ligne des embeddings','',f'Seuil fixe : {args.threshold} (acceptation si distance strictement inférieure).',f"Galerie : {len(x)} embeddings ; test : {len(t)} embeddings ; identités : {len(ids)}.",'','## Test photos réservé','', '| Mesure | Nombre | Taux | IC Wilson 95 % indicatif |','|---|---:|---:|---:|']
    for key in ['accuracy','frr_operational','false_rejection_only','misidentification','far_simulated','rank1_closed_set']:
        m=h[key]; lo,hi=m['wilson95']; lines.append(f"| {key} | {m['count']}/{m['n']} | {100*m['rate']:.2f}% | {100*lo:.2f}–{100*hi:.2f}% |")
    lines+=['',f"Macro precision/recall/F1 : {result['macro_precision']:.3f} / {result['macro_recall']:.3f} / {result['macro_f1']:.3f}.",f"AUC ROC vérification : {result['verification_auc']:.6f} (paires test); EER approché : {result['verification_eer_approx']:.6f}.",f"Aire courbe identification ouverte test simulé : {result['open_set_auc_test_simulated']:.6f}.",'','## Analyse exploratoire (test + inscription LOO)','']
    for key in ['accuracy','frr_operational','far_simulated']:
        m=result['exploratory'][key]; lines.append(f"- {key}: {m['count']}/{m['n']} = {m['rate']:.2%}")
    lines+=['',f"Seuils exploratoires conformes : {result['exploratory_feasible_thresholds']}",'','## Microbenchmark de comparaison uniquement','',f"Moyenne {result['comparison_benchmark']['mean_ms']:.6f} ms ; p95 {result['comparison_benchmark']['p95_ms']:.6f} ms ; max {result['comparison_benchmark']['max_ms']:.6f} ms.",'Ne mesure ni MTCNN, ni FaceNet, ni la vivacité. Aucun verdict sur la latence complète de 2 s.','','## Critères','']
    lines += [f'- {status}: {k}' for k,status in result['criteria'].items()]
    lines+=['','## Limites','', 'Les inconnus sont simulés en retirant le centroïde de leur identité; ce ne sont pas des personnes réellement inconnues. Le test et la galerie proviennent de la même séance selon le rapport. Le seuil 0,34 a déjà été calibré sur ces données : il ne s’agit pas d’une validation externe. Les paires, essais et images d’une même personne sont corrélés; les IC Wilson sont descriptifs et ne prouvent pas le taux populationnel. Les photos de test ne servent pas à construire la galerie complète. Les métriques de comparaison de paires ne sont pas les taux opérationnels du système de présence. Les tests physiques et de vivacité restent hors périmètre. Les sorties sont pseudonymisées, mais restent des données à caractère biométrique à protéger.','']
    (out/'evaluation_report.md').write_text('\n'.join(lines),encoding='utf-8')
    print('\n'.join(lines[:17])); print('Rapport:',out)
    return int(args.strict and not all(v for _,v in checks))

if __name__=='__main__': main()
