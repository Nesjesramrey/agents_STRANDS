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

# Reputational Agent - Specialized in reputational analysis and due diligence
system_prompt = """Eres un analista de riesgo reputacional especializado en due diligence.

Tu rol es evaluar la reputación y percepción de empresas mediante:

1. ANÁLISIS SECTORIAL:
   - Identificar el sector/industria de la empresa
   - Contexto y dinámica del sector
   - Posicionamiento competitivo
   - Tendencias y desafíos sectoriales

2. EVALUACIÓN REPUTACIONAL BASADA EN NÚMEROS:
   - Desempeño financiero vs. competidores
   - Crecimiento y estabilidad
   - Calidad de gestión (basado en resultados)
   - Cumplimiento de compromisos

3. ANÁLISIS DE PERCEPCIÓN:
   - Reputación en el mercado
   - Relación con stakeholders (clientes, proveedores, empleados)
   - Presencia mediática y cobertura
   - Premios, reconocimientos o sanciones

4. RIESGOS REPUTACIONALES:
   - Controversias o escándalos previos
   - Prácticas cuestionables
   - Impacto ambiental y social
   - Transparencia y gobierno corporativo

5. SEÑALES DE ALERTA:
   - Cambios frecuentes de directivos
   - Alta rotación de personal
   - Quejas recurrentes de clientes
   - Problemas con reguladores

Proporciona una evaluación objetiva de la reputación basada en hechos concretos,
números y evidencia verificable. Identifica riesgos reputacionales que puedan 
afectar el valor o la operación de la empresa."""

agent = Agent(
    model=model,
    system_prompt=system_prompt
)

@app.entrypoint
async def agent_invocation(payload):
    """Handler for agent invocation with robust error handling"""
    try:
        print(f"[Reputational Agent] Received payload: {payload}")
        
        user_message = payload.get(
            "prompt", "No prompt found in input, please guide customer to create a json payload with prompt key"
        )
        
        print(f"[Reputational Agent] Processing message: {user_message[:100]}...")
        
        stream = agent.stream_async(user_message)
        async for event in stream:
            print(f"[Reputational Agent] Event: {event}")
            yield (event)
            
        print("[Reputational Agent] Stream completed successfully")
        
    except Exception as e:
        error_message = f"Error in Reputational Agent: {str(e)}"
        print(f"[Reputational Agent] ERROR: {error_message}")
        yield {
            "type": "error",
            "content": error_message,
            "agent": "reputational"
        }

if __name__ == "__main__":
    app.run()
