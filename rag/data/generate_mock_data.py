import os
import random
from datetime import datetime, timedelta
import pandas as pd
from faker import Faker

def generate_data(num_patients=50, num_appointments=150):
    fake = Faker('pt_BR')
    Faker.seed(42)
    random.seed(42)

    # Criar diretório data/raw se não existir
    os.makedirs('/data/raw', exist_ok=True)
    os.makedirs('data/raw', exist_ok=True)

    # 1. Gerar Pacientes
    patients = []
    start_date = datetime.now() - timedelta(days=365)
    
    for i in range(1, num_patients + 1):
        name = fake.name()
        phone = fake.cellphone_number()
        email = fake.email()
        date_of_birth = fake.date_of_birth(minimum_age=5, maximum_age=85).strftime('%Y-%m-%d')
        created_at = fake.date_time_between(start_date=start_date, end_date=datetime.now()).strftime('%Y-%m-%d %H:%M:%S')
        patients.append({
            'id': i,
            'name': name,
            'phone': phone,
            'email': email,
            'date_of_birth': date_of_birth,
            'created_at': created_at
        })
    
    df_patients = pd.DataFrame(patients)
    df_patients.to_csv('data/raw/patients.csv', index=False)
    # Salvar também no path absoluto montado no docker
    df_patients.to_csv('/data/raw/patients.csv', index=False)

    # 2. Gerar Agendamentos
    treatments = {
        'Limpeza': 150.00,
        'Restauração': 220.00,
        'Canal': 850.00,
        'Extração': 350.00,
        'Implante': 2800.00,
        'Clareamento': 600.00,
        'Consulta Geral': 100.00,
        'Ortodontia': 150.00
    }
    
    statuses = ['completed', 'scheduled', 'cancelled']
    appointments = []
    
    # Gerar agendamentos nos últimos 60 dias e próximos 30 dias
    app_start_date = datetime.now() - timedelta(days=60)
    
    for i in range(1, num_appointments + 1):
        patient_id = random.randint(1, num_patients)
        treatment = random.choice(list(treatments.keys()))
        price = treatments[treatment]
        
        # Hora do agendamento comercial (8h às 17h)
        days_offset = random.randint(0, 90)
        app_time = app_start_date + timedelta(days=days_offset)
        hour = random.randint(8, 17)
        minute = random.choice([0, 30])
        app_time = app_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        # Definir status baseado no tempo
        if app_time < datetime.now():
            status = random.choices(['completed', 'cancelled'], weights=[85, 15])[0]
        else:
            status = random.choices(['scheduled', 'cancelled'], weights=[90, 10])[0]
            
        notes = random.choice([
            "Paciente relatou dor leve.",
            "Primeira consulta do paciente.",
            "Retorno de tratamento anterior.",
            "Necessário tirar radiografia.",
            None, None, None # A maioria sem notas
        ])
        
        created_at = (app_time - timedelta(days=random.randint(1, 15))).strftime('%Y-%m-%d %H:%M:%S')
        
        appointments.append({
            'id': i,
            'patient_id': patient_id,
            'appointment_time': app_time.strftime('%Y-%m-%d %H:%M:%S'),
            'status': status,
            'treatment': treatment,
            'price': price,
            'notes': notes,
            'created_at': created_at
        })
        
    df_appointments = pd.DataFrame(appointments)
    df_appointments.to_csv('data/raw/appointments.csv', index=False)
    df_appointments.to_csv('/data/raw/appointments.csv', index=False)
    
    print(f"Mock data gerado com sucesso: {num_patients} pacientes e {num_appointments} agendamentos.")

if __name__ == '__main__':
    generate_data()
