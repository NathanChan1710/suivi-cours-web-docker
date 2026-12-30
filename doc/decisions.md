# Décisions et écarts Web-App

## Journal de questions GRILL-ME

Les décisions ci-dessous sont des hypothèses de travail à confirmer pendant la revue.

| Question | Hypothèse retenue |
|---|---|
| Faut-il changer le métier ? | Conserver le suivi des cours. |
| Où employer AG Grid ? | Dans la liste des cours et dans le détail des séances, avec tri et filtres. |
| Quel graphique Highcharts ? | Camembert du temps par cours, hors cours sans séance. |
| Comment modéliser ? | Trois entités et deux relations un-à-plusieurs. |
| Comment présenter JDL ? | Fichier course.jdl aligné sur le domaine, avec CourseDocument pour le support. |
| Quelle langue ? | Français pour les explications, anglais pour le lexique. |
| Quels tests ? | Vitest pour les calculs et Playwright pour les parcours. |
| Client généré ? | Export du contrat conseillé, fetch conservé. |
| Quelle vidéo ? | Parcours création, séance, PDF et statistiques. |
| Quelle stratégie Git ? | Conserver develop et feature/* selon le choix de l’étudiant. |
| Prompts initiaux disponibles ? | À récupérer auprès de l’étudiant, historique de cette adaptation à conserver séparément. |

## Points de vigilance

Le workflow Container décrit develop et feature/*. Le cours Web-App demande main et rebase systématique. Le workflow conservé diffère du push direct sur main demandé en Web-App. Faire valider cet écart par les enseignants. Les livrables de conception ajoutés après développement doivent être présentés comme une reconstruction du modèle existant.

La soutenance exige de pouvoir expliquer chaque couche et ajouter une fonctionnalité sans assistance. Une répétition orale reste nécessaire.

## Choix confirmés par l’étudiant

Les hypothèses de travail ci-dessus ont été confirmées pendant la revue GRILL-ME. Les réponses exactes sont résumées dans doc/prompts.md. Le choix de conserver develop et feature/* laisse un écart explicite avec le workflow demandé en Web-App.
