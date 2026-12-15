"""Évaluation identification, vérification et calibration; moteur original inchangé."""
import math
import numpy as np
import pandas as pd
from scripts.recognize import build_library, identify


def wilson(k,n,z=1.95996398454):
    if not n: return [None,None]
    p=k/n; den=1+z*z/n; center=(p+z*z/(2*n))/den
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,center-half),min(1,center+half)]


def rate(k,n):
    return {'count':int(k),'n':int(n),'rate':float(k/n) if n else None,'wilson95':wilson(k,n)}


def scores(e, C):
    return 1.0-C @ (e/np.linalg.norm(e))


def samples(x,en,t,te):
    ids,C=build_library(x,en.person_id.to_numpy()); ids=list(ids)
    def row(e,r,centroids,source):
        d=scores(e,centroids); order=np.argsort(d,kind='stable'); j=int(order[0]); true=ids.index(r.person_id)
        return {'source':source,'filename':r.filename,'true_id':r.person_id,'nearest_id':ids[j],'distance':float(d[j]),'true_distance':float(d[true]),'rank':int(np.where(order==true)[0][0])+1,'margin':float(d[order[1]]-d[j])}
    genuine=[]; pairs=[]; unknown=[]
    for e,r in zip(t,te.itertuples(index=False)):
        genuine.append(row(e,r,C,'test'))
        d=scores(e,C)
        for p,dist in zip(ids,d): pairs.append({'filename':r.filename,'true_id':r.person_id,'claimed_id':p,'genuine':p==r.person_id,'distance':float(dist)})
    for i,(e,r) in enumerate(zip(x,en.itertuples(index=False))):
        mask=en.person_id.to_numpy()==r.person_id; mask[i]=False
        if not mask.any(): continue
        c=C.copy(); m=x[mask].mean(axis=0); c[ids.index(r.person_id)]=m/np.linalg.norm(m)
        genuine.append(row(e,r,c,'enroll_loo'))
    for data,df,source in [(t,te,'test'),(x,en,'enroll')]:
        for e,r in zip(data,df.itertuples(index=False)):
            keep=[i for i,p in enumerate(ids) if p!=r.person_id]
            d=scores(e,C[keep]); j=int(np.argmin(d))
            unknown.append({'source':source,'filename':r.filename,'hidden_id':r.person_id,'nearest_id':ids[keep[j]],'distance':float(d[j])})
    return ids,C,pd.DataFrame(genuine),pd.DataFrame(unknown),pd.DataFrame(pairs)


def decisions(g,u,thr):
    accepted=g.distance.lt(thr); correct=accepted & g.true_id.eq(g.nearest_id)
    return {'accuracy':rate(correct.sum(),len(g)), 'false_rejection_only':rate((~accepted).sum(),len(g)), 'misidentification':rate((accepted & ~g.true_id.eq(g.nearest_id)).sum(),len(g)), 'frr_operational':rate((~correct).sum(),len(g)), 'far_simulated':rate(u.distance.lt(thr).sum(),len(u)), 'rank1_closed_set':rate(g.true_id.eq(g.nearest_id).sum(),len(g))}


def verification(p,thr):
    g=p[p.genuine]; u=p[~p.genuine]
    return {'fmr_pairs':rate(u.distance.lt(thr).sum(),len(u)), 'fnmr_pairs':rate(g.distance.ge(thr).sum(),len(g))}


def curve(positive,negative,eligible=None):
    positive=np.asarray(positive,dtype=float); negative=np.asarray(negative,dtype=float)
    eligible=np.ones(len(positive),dtype=bool) if eligible is None else np.asarray(eligible,dtype=bool)
    # Franchir chaque distance observée avec la règle stricte d < seuil.
    thresholds=np.r_[-1., np.nextafter(np.unique(np.r_[positive,negative]),np.inf), 3.]
    fpr=np.array([(negative<z).mean() for z in thresholds]); tpr=np.array([((positive<z)&eligible).mean() for z in thresholds])
    area=float(np.sum(np.diff(fpr)*(tpr[1:]+tpr[:-1])/2))
    return pd.DataFrame({'threshold':thresholds,'fpr':fpr,'tpr':tpr}),area


def sweep(g,u):
    rows=[]
    for th in np.round(np.arange(.05,.801,.01),2):
        m=decisions(g,u,th)
        rows.append({'threshold':th,'far':m['far_simulated']['rate'],'frr':m['frr_operational']['rate'],'misidentification':m['misidentification']['rate']})
    return pd.DataFrame(rows)


def confusion(ids,g,u,thr):
    labels=ids+['inconnu']; cm=pd.DataFrame(0,index=labels,columns=labels)
    for r in g.itertuples(): cm.loc[r.true_id,r.nearest_id if r.distance<thr else 'inconnu']+=1
    for r in u.itertuples(): cm.loc['inconnu',r.nearest_id if r.distance<thr else 'inconnu']+=1
    cm.index.name='true_id'; return cm


def class_metrics(ids,cm):
    rows=[]
    for p in ids:
        tp=int(cm.loc[p,p]); actual=int(cm.loc[p].sum()); predicted=int(cm[p].sum())
        precision=tp/predicted if predicted else 0.; recall=tp/actual if actual else 0.
        rows.append({'person_id':p,'support':actual,'correct':tp,'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0.})
    return pd.DataFrame(rows)


def evaluate(x,en,t,te,thr,out):
    ids,C,g,u,p=samples(x,en,t,te); gt=g[g.source=='test'].copy(); ut=u[u.source=='test'].copy()
    gt['predicted_id']=np.where(gt.distance.lt(thr),gt.nearest_id,'inconnu'); gt['correct']=gt.predicted_id.eq(gt.true_id)
    # Parité avec la fonction de production, pour chaque embedding de test.
    for e,r in zip(t,gt.itertuples()):
        pred,d=identify(e,ids,C,thr)
        if pred!=r.predicted_id or not np.isclose(d,r.distance): raise RuntimeError('Divergence du moteur original')
    for df,name in [(gt,'test_predictions'),(g,'genuine_scores'),(u,'simulated_unknown_scores'),(p,'verification_pairs')]: df.to_csv(out/f'{name}.csv',index=False)
    cm=confusion(ids,gt,ut,thr); cm_all=confusion(ids,gt,u,thr)
    cm.to_csv(out/'confusion_test_only.csv'); cm_all.to_csv(out/'confusion_report_compatible.csv')
    cl=class_metrics(ids,cm); cl.to_csv(out/'per_identity.csv',index=False)
    sw=sweep(gt,ut); sw_all=sweep(g,u); sw.to_csv(out/'threshold_sweep_test.csv',index=False); sw_all.to_csv(out/'threshold_sweep_exploratory.csv',index=False)
    roc,auc=curve(p[p.genuine].distance,p[~p.genuine].distance); roc.to_csv(out/'roc_verification.csv',index=False)
    opens,area=curve(gt.distance,ut.distance,gt.true_id.eq(gt.nearest_id)); opens.to_csv(out/'open_set_curve.csv',index=False)
    roc_all,area_all=curve(g.distance,u.distance,g.true_id.eq(g.nearest_id)); roc_all.to_csv(out/'open_set_exploratory.csv',index=False)
    feasible=sw_all[(sw_all.far<.05)&(sw_all.frr<.05)]
    # Exploratoire seulement: pas de sélection puis validation sur les mêmes scores.
    range_ok=feasible.threshold.tolist()
    idx=int(np.argmin(np.abs(roc.fpr-(1-roc.tpr))))
    result={'threshold':thr,'held_out':decisions(gt,ut,thr),'exploratory':decisions(g,u,thr),'verification':verification(p,thr),'verification_auc':auc,'verification_eer_approx':float((roc.fpr.iloc[idx]+1-roc.tpr.iloc[idx])/2),'open_set_auc_test_simulated':area,'open_set_auc_exploratory':area_all,'macro_precision':float(cl.precision.mean()),'macro_recall':float(cl.recall.mean()),'macro_f1':float(cl.f1.mean()),'exploratory_feasible_thresholds':range_ok,'production_parity_count':len(gt)}
    return result, (cm,cm_all,sw,sw_all,roc,opens,gt,ut)
