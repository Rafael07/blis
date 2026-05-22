
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select status
from "dental_clinic"."analytics"."fact_appointments"
where status is null



  
  
      
    ) dbt_internal_test