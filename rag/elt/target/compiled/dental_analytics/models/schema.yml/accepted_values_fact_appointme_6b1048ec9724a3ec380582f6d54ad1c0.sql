
    
    

with all_values as (

    select
        status as value_field,
        count(*) as n_records

    from "dental_clinic"."analytics"."fact_appointments"
    group by status

)

select *
from all_values
where value_field not in (
    'completed','scheduled','cancelled'
)


