select
    id as appointment_id,
    patient_id,
    cast(appointment_time as timestamp) as appointment_time,
    status,
    treatment,
    cast(price as numeric(10, 2)) as price,
    notes,
    case when status = 'cancelled' then true else false end as is_cancelled,
    cast(created_at as timestamp) as created_at
from {{ source('raw_data', 'appointments') }}
