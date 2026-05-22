select
    id as patient_id,
    name,
    phone,
    email,
    date_of_birth,
    extract(year from age(cast(date_of_birth as date)))::int as age,
    cast(created_at as timestamp) as created_at
from {{ source('raw_data', 'patients') }}
