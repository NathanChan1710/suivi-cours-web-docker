# Besoin et langage métier

## Description fonctionnelle

Campus aide un étudiant à retrouver ses cours, consigner ses séances, conserver ses supports PDF et comprendre la répartition du temps enregistré. Une instance représente un espace partagé. Les statistiques portent sur les séances enregistrées, y compris celles datées dans le futur si elles ont été saisies.

## Écrans

| Vue | Besoin | Actions |
|---|---|---|
| Mes cours | Retrouver les matières | Créer, ouvrir et modifier un cours |
| Détail du cours | Consulter le contenu | Modifier ou supprimer le cours, gérer les séances et PDF |
| Formulaire de cours | Renseigner une matière | Saisir nom, code et description |
| Formulaire de séance | Enregistrer une activité | Saisir sujet, date, durée et notes |
| Statistiques | Comprendre la répartition du temps | Consulter les totaux et le graphique |

## Ubiquitous Language

| Terme anglais | Définition |
|---|---|
| Course | Matière identifiée par un nom, avec un code et une description facultatifs. |
| CourseSession | Occurrence datée d’une activité liée à un seul cours, avec une durée en minutes et un sujet. |
| Document | Métadonnées d’un support PDF associé à un seul cours. Le contenu est conservé dans le stockage de fichiers. |
| Study time | Somme des durées des séances enregistrées, exprimée en minutes. |
| Course statistics | Agrégats calculés à partir des cours et de leurs séances. |

## Progression

Une matière peut renseigner le nombre de cours complétés et le total prévu. Ces compteurs sont indépendants des séances datées utilisées pour calculer le temps étudié. Les valeurs initiales proviennent de la capture fournie par l’étudiant. L’import est disponible dans `scripts/seed_courses.py` et les données dans `data/courses.json`.
