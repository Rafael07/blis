
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select name
from "dental_clinic"."analytics"."dim_patients"
where name is null



  
  
      
    ) dbt_internal_test