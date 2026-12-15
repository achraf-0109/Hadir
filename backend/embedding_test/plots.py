"""Graphiques non interactifs, reproductibles et sans images biométriques."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def save(fig,out,name):
    fig.tight_layout(); fig.savefig(out/f'{name}.png',dpi=170); plt.close(fig)


def plots(out,thr,cm,cm_all,sw,sw_all,roc,opens,gt,ut):
    for matrix,name in [(cm,'confusion_test_only'),(cm_all,'confusion_report_compatible')]:
        fig,ax=plt.subplots(figsize=(7,5)); im=ax.imshow(matrix.values,cmap='Blues'); fig.colorbar(im,ax=ax)
        ax.set_xticks(range(len(matrix.columns)),matrix.columns,rotation=40,ha='right'); ax.set_yticks(range(len(matrix.index)),matrix.index)
        for i,j in np.ndindex(matrix.shape):
            v=matrix.iloc[i,j]; ax.text(j,i,str(v),ha='center',va='center',color='white' if v>matrix.values.max()/2 else 'black')
        ax.set(xlabel='Prédit',ylabel='Réel (inconnu simulé)',title=f'Matrice de confusion — seuil {thr:.2f}')
        save(fig,out,name)
    fig,ax=plt.subplots(figsize=(8,4.5))
    for df,label,style in [(sw,'test','-'),(sw_all,'exploratoire','--')]:
        ax.plot(df.threshold,100*df.far,style,label=f'FAR simulé ({label})'); ax.plot(df.threshold,100*df.frr,style,label=f'FRR ({label})')
    ax.axvline(thr,color='gray',ls=':'); ax.axhline(5,color='gray',ls=':'); ax.set(xlabel='Seuil',ylabel='Taux (%)',ylim=(-2,102)); ax.legend(); ax.grid(alpha=.25); save(fig,out,'threshold_sweep')
    fig,ax=plt.subplots(figsize=(6,5)); ax.plot(roc.fpr,roc.tpr,label='ROC vérification (paires)'); ax.plot(opens.fpr,opens.tpr,label='Identification ouverte (simulation)'); ax.plot([0,1],[0,1],'--',color='gray'); ax.set(xlabel='Taux de fausse acceptation',ylabel='Taux de succès',xlim=(-.02,1.02),ylim=(-.02,1.02)); ax.legend(); ax.grid(alpha=.25); save(fig,out,'roc_curves')
    fig,ax=plt.subplots(figsize=(7,4.5)); bins=np.linspace(0, max(.8,float(gt.distance.max()),float(ut.distance.max()))+.02,25); ax.hist(gt.distance,bins=bins,alpha=.6,label='Test inscrit'); ax.hist(ut.distance,bins=bins,alpha=.6,label='Inconnu simulé'); ax.axvline(thr,color='black',ls='--',label='Seuil'); ax.set(xlabel='Distance cosinus minimale',ylabel='Effectif'); ax.legend(); save(fig,out,'distance_distribution')
