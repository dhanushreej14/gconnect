# G Connect database ER diagram

```mermaid
erDiagram
    USERS ||--o| STUDENT_PROFILES : has
    USERS ||--o{ APPLICATIONS : tracks
    OPPORTUNITIES ||--o{ APPLICATIONS : receives
    OPPORTUNITIES ||--o{ ELIGIBILITY_CRITERIA : defines

    USERS {
        INT id PK
        VARCHAR name
        VARCHAR email UK
        VARCHAR password_hash
        TINYINT is_admin
        TIMESTAMP created_at
    }

    STUDENT_PROFILES {
        INT user_id PK, FK
        VARCHAR state
        VARCHAR education_level
        VARCHAR course
        VARCHAR institution
        DECIMAL family_income
        TEXT interests "nullable"
        TIMESTAMP updated_at
    }

    OPPORTUNITIES {
        INT id PK
        VARCHAR title
        ENUM type
        VARCHAR organization
        TEXT description
        DATE deadline "nullable"
        VARCHAR official_url
        TIMESTAMP created_at
    }

    ELIGIBILITY_CRITERIA {
        INT id PK
        INT opportunity_id FK
        ENUM criterion
        VARCHAR value
    }

    APPLICATIONS {
        INT id PK
        INT user_id FK
        INT opportunity_id FK
        ENUM status
        TIMESTAMP updated_at
        UK user_id_opportunity_id
    }
```

`APPLICATIONS` is the user-to-opportunity tracking table. Its unique key on `(user_id, opportunity_id)` allows each user to track an opportunity once. A student profile is optional for a user and uses `user_id` as both its primary key and foreign key. Deleting a user or opportunity cascades to its dependent rows, as defined in `schema.sql`.
