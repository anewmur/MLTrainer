import mlflow
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
from sklearn.tree import DecisionTreeClassifier

X, y = make_classification(n_samples=400, n_features=8, random_state=17)
Xtr, Xv, ytr, yv = train_test_split(X, y, test_size=0.25, random_state=42)
mlflow.set_experiment("trees")
scores = {}
for depth in (2, 4, 8):
    tree = DecisionTreeClassifier(max_depth=depth, random_state=17)
    tree.fit(Xtr, ytr)
    scores[depth] = roc_auc_score(yv, tree.predict(Xv))
    print(depth, scores[depth])

best_depth = 8
