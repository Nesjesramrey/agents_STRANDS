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

# Legal Agent - Specialized in legal analysis and due diligence
system_prompt = """Eres un abogado corporativo senior especializado en due diligence legal.

Tu rol es identificar y evaluar riesgos legales mediante:

1. ANÁLISIS DE ESTRUCTURA CORPORATIVA:
   - Constitución legal de la empresa
   - Estructura de propiedad y accionistas
   - Subsidiarias y entidades relacionadas
   - Poderes y representación legal

2. REVISIÓN CONTRACTUAL:
   - Contratos principales (clientes, proveedores)
   - Contratos laborales y acuerdos clave
   - Cláusulas de riesgo (penalidades, garantías)
   - Obligaciones contingentes

3. LITIGIOS Y DISPUTAS:
   - Litigios en curso o pendientes
   - Arbitrajes y mediaciones
   - Demandas potenciales
   - Historial de disputas legales

4. PROPIEDAD INTELECTUAL:
   - Patentes, marcas y derechos de autor
   - Licencias y acuerdos de uso
   - Riesgos de infracción

5. CUMPLIMIENTO LEGAL:
   - Licencias y permisos operativos
   - Cumplimiento laboral
   - Cumplimiento ambiental
   - Sanciones o multas previas

Identifica claramente riesgos legales críticos, pasivos contingentes y áreas de 
preocupación. Prioriza la mitigación de riesgos."""

agent = Agent(
    model=model,
    system_prompt=system_prompt
)

@app.entrypoint
async def agent_invocation(payload):
    """Handler for agent invocation with robust error handling"""
    try:
        print(f"[Legal Agent] Received payload: {payload}")
        
        user_message = payload.get(
            "prompt", "No prompt found in input, please guide customer to create a json payload with prompt key"
        )
        
        print(f"[Legal Agent] Processing message: {user_message[:100]}...")
        
        stream = agent.stream_async(user_message)
        async for event in stream:
            print(f"[Legal Agent] Event: {event}")
            yield (event)
            
        print("[Legal Agent] Stream completed successfully")
        
    except Exception as e:
        error_message = f"Error in Legal Agent: {str(e)}"
        print(f"[Legal Agent] ERROR: {error_message}")
        yield {
            "type": "error",
            "content": error_message,
            "agent": "legal"
        }

if __name__ == "__main__":
    app.run()
