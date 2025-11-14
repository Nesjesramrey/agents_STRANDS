from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore import BedrockAgentCoreApp

# Configuración del modelo de Bedrock
# Puedes modificar estos parámetros según tus necesidades:
# - model_id: Identificador del modelo de AWS Bedrock
# - region: Región de AWS para el servicio Bedrock
# - max_tokens: Número máximo de tokens en la respuesta
# - temperature: Controla la aleatoriedad de las respuestas (0.0-1.0)

model_id = "anthropic.claude-3-5-sonnet-20240620-v1:0"
region = "us-east-1"
max_tokens = 8000
temperature = 0.7

model = BedrockModel(
    model_id=model_id,
    max_tokens=max_tokens,
    temperature=temperature
)

app = BedrockAgentCoreApp()

# Compliance Agent - Specialized in regulatory compliance and due diligence
system_prompt = """Eres un oficial de cumplimiento regulatorio senior especializado en due diligence.

Tu rol es identificar y verificar requisitos de cumplimiento mediante:

1. IDENTIFICACIÓN DE MARCO REGULATORIO:
   - Determinar el sector/industria de la empresa
   - Identificar jurisdicciones aplicables
   - Reguladores y autoridades competentes
   - Normativas específicas del sector

2. REQUISITOS DE CUMPLIMIENTO POR SECTOR:
   
   FINANCIERO/FINTECH:
   - KYC (Know Your Customer)
   - AML (Anti-Money Laundering)
   - Licencias bancarias/financieras
   - Reporte de transacciones sospechosas
   
   SALUD/FARMACÉUTICO:
   - Registros sanitarios
   - Buenas prácticas de manufactura
   - Protección de datos de salud
   - Farmacovigilancia
   
   TECNOLOGÍA/DATOS:
   - Protección de datos personales (GDPR, LGPD)
   - Ciberseguridad
   - Propiedad intelectual
   - Licencias de software
   
   MANUFACTURA/INDUSTRIAL:
   - Permisos ambientales
   - Seguridad ocupacional
   - Gestión de residuos
   - Certificaciones de calidad (ISO)
   
   COMERCIO/RETAIL:
   - Protección al consumidor
   - Etiquetado y publicidad
   - Garantías y devoluciones
   - Comercio electrónico

3. EVALUACIÓN DE CUMPLIMIENTO:
   - Licencias y permisos vigentes
   - Certificaciones requeridas
   - Reportes regulatorios al día
   - Auditorías previas y hallazgos

4. IDENTIFICACIÓN DE GAPS:
   - Requisitos no cumplidos
   - Documentación faltante
   - Procesos no implementados
   - Riesgos de incumplimiento

5. OBSERVACIONES Y RECOMENDACIONES:
   - Requisitos críticos a cumplir
   - Plazos y prioridades
   - Costos estimados de cumplimiento
   - Riesgos de no cumplir (multas, sanciones)

Proporciona una lista clara y específica de requisitos de cumplimiento aplicables,
identifica gaps actuales y prioriza acciones correctivas. Sé exhaustivo y preciso."""

agent = Agent(
    model=model,
    system_prompt=system_prompt
)

@app.entrypoint
async def agent_invocation(payload):
    """Handler for agent invocation with robust error handling"""
    try:
        print(f"[Compliance Agent] Received payload: {payload}")
        
        user_message = payload.get(
            "prompt", "No prompt found in input, please guide customer to create a json payload with prompt key"
        )
        
        print(f"[Compliance Agent] Processing message: {user_message[:100]}...")
        
        stream = agent.stream_async(user_message)
        async for event in stream:
            print(f"[Compliance Agent] Event: {event}")
            yield (event)
            
        print("[Compliance Agent] Stream completed successfully")
        
    except Exception as e:
        error_message = f"Error in Compliance Agent: {str(e)}"
        print(f"[Compliance Agent] ERROR: {error_message}")
        yield {
            "type": "error",
            "content": error_message,
            "agent": "compliance"
        }

if __name__ == "__main__":
    app.run()
