# Modèle du domaine et architecture

## UML

```mermaid
classDiagram
  class Course {
    +int id
    +string title
    +string code
    +string description
    +int completed_lessons
    +int total_lessons
    +datetime created_at
  }
  class CourseSession {
    +int id
    +datetime session_date
    +int duration_minutes
    +string subject
    +string notes
  }
  class Document {
    +string id
    +string filename
    +string stored_name
    +datetime created_at
  }
  Course "1" --> "0..*" CourseSession : contains
  Course "1" --> "0..*" Document : contains
```

Un cours possède zéro ou plusieurs séances et documents. Chaque enfant appartient à un cours. Les relations sont représentées par des clés étrangères dans PostgreSQL. Supprimer un cours supprime ses enfants et entraîne la suppression des fichiers associés par l’API.

## Architecture

```mermaid
flowchart LR
  Browser --> SPA[React SPA / Nginx]
  SPA --> Courses[Courses API / FastAPI]
  SPA --> Stats[Stats API / FastAPI]
  Stats --> Courses
  Courses --> ORM[SQLAlchemy]
  ORM --> DB[(PostgreSQL)]
  Courses --> Files[Volume PDF]
```

FastAPI publie le contrat OpenAPI. Le frontend utilise fetch avec des routes relatives. Alembic applique les migrations du modèle relationnel. La séparation des statistiques permet de calculer les agrégats à partir de la source de vérité des cours. Les modèles et croquis de cette adaptation ont été produits après une première version du code.

Le fichier `course.jdl` représente le domaine pour JDL Studio. Les noms et types sont adaptés aux conventions JHipster. Le code Python reste la référence d’exécution.
