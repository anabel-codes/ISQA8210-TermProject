# Current application data model

I updated this ERD from the Django models to document the integrated application, building on Cole's original data model. The standalone SQL remains the original reference; Django migrations define the running database.

The LISTING table includes editable City at creation and the JSON features list. Latitude and longitude were removed by migration 0003_remove_map_pin. The administrator and last modifier reference Django's auth_user table. The diagram includes failed-inquiry recovery and its optional resend administrator.

The auth_user box shows identity fields only. Django also owns its password, group, permission, session and migration tables. Audit entity_name/entity_id is a descriptive reference, not a database foreign key. A nullable parent link is shown as zero-or-one. All database column names in the domain boxes come from Django metadata.

```mermaid
erDiagram
    auth_user {
        auto id PK
        char username
        char first_name
        char last_name
        char email
        boolean is_active
    }
    PROPERTY_TYPE {
        bigauto id PK
        char name
    }
    NEIGHBORHOOD {
        bigauto id PK
        char name
    }
    LISTING_STATUS {
        bigauto id PK
        char name
    }
    PRICE_RANGE {
        bigauto id PK
        char name
        decimal lower_value
        decimal upper_value
    }
    LISTING {
        bigauto id PK
        char street_address
        char city
        char state
        char zip_code
        decimal price
        text description
        json features
        positivesmallinteger bedrooms
        decimal bathrooms
        positivesmallinteger garage_spaces
        positiveinteger square_feet
        positiveinteger lot_size "nullable"
        positivesmallinteger year_built "nullable"
        foreignkey property_type_id FK
        foreignkey neighborhood_id FK
        foreignkey price_range_id FK "nullable"
        foreignkey current_status_id FK
        boolean is_active
        boolean is_featured
        foreignkey administrator_id FK
        foreignkey last_modified_by_id FK
        datetime date_created
        datetime date_updated
        date date_sold "nullable"
    }
    LISTING_PHOTO {
        bigauto id PK
        foreignkey listing_id FK
        file image_file
        positivesmallinteger display_order
        char alternative_text
    }
    LOCAL_AREA_CATEGORY {
        bigauto id PK
        char name
    }
    LOCAL_AREA_ENTRY {
        bigauto id PK
        foreignkey category_id FK
        char title
        text description
        char web_link
        boolean is_active
        foreignkey editor_id FK
        datetime date_updated
    }
    SITE_PROFILE {
        bigauto id PK
        char broker_name
        text biography
        file portrait_image_file
        char office_address
        char phone
        char website
        char email
        foreignkey editor_id FK
        datetime date_updated
    }
    SEARCH_LOG {
        bigauto id PK
        datetime date_time
        foreignkey property_type_id FK "nullable"
        foreignkey neighborhood_id FK "nullable"
        foreignkey price_range_id FK "nullable"
        boolean is_completed
    }
    AUDIT_LOG {
        bigauto id PK
        foreignkey administrator_id FK
        datetime date_time
        char action
        char entity_name
        positiveinteger entity_id
        text change_summary
    }
    inquiries_failedinquiry {
        bigauto id PK
        char name
        char email
        text message
        foreignkey listing_id FK "nullable"
        char listing_url
        datetime created_at
        datetime sent_at "nullable"
        foreignkey resent_by_id FK "nullable"
    }
    PROPERTY_TYPE ||--o{ LISTING : property_type
    NEIGHBORHOOD ||--o{ LISTING : neighborhood
    PRICE_RANGE |o--o{ LISTING : price_range
    LISTING_STATUS ||--o{ LISTING : current_status
    auth_user ||--o{ LISTING : administrator
    auth_user ||--o{ LISTING : last_modified_by
    LISTING ||--o{ LISTING_PHOTO : listing
    LOCAL_AREA_CATEGORY ||--o{ LOCAL_AREA_ENTRY : category
    auth_user ||--o{ LOCAL_AREA_ENTRY : editor
    auth_user ||--o{ SITE_PROFILE : editor
    PROPERTY_TYPE |o--o{ SEARCH_LOG : property_type
    NEIGHBORHOOD |o--o{ SEARCH_LOG : neighborhood
    PRICE_RANGE |o--o{ SEARCH_LOG : price_range
    auth_user ||--o{ AUDIT_LOG : administrator
    LISTING |o--o{ inquiries_failedinquiry : listing
    auth_user |o--o{ inquiries_failedinquiry : resent_by
```

LISTING has a positive-price constraint and a conditional unique constraint permitting one featured listing. LISTING_PHOTO has unique listing/display_order pairs and permits only slots 1 through 4; the form requires exactly four photos. Price bands include the lower bound and exclude the upper bound. Deactivation preserves listings and their photographs.

Regenerate after model changes:

```bash
python manage.py shell -c "exec(open('deploy/export_erd.py').read())"
```

This is documentation only. Use migrations to initialize or update the database; do not run the original reference SQL against the Django database.
