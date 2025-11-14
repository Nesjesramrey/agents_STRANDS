import asyncio
import sys
import os

# Agregar el directorio actual al path para importar el agente
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Importar el agente
from agent_1 import agent_invocation

async def test_agent():
    """Prueba completa del agente con un PDF de S3"""
    
    # Simular el payload que envía el backend
    s3_uri = "s3://creditsense-agent-uploads/agent-uploads/53db7c06-c655-4b63-ab4a-c6825056ecde/Flux - EdoFin 2024 para PoC Xami_One.pdf"
    
    payload = {
        "prompt": f"""Analiza los estados financieros de la empresa y proporciona un análisis detallado de:
1. Ratios financieros (liquidez, solvencia, rentabilidad)
2. Flujo de caja
3. Riesgos financieros identificados
4. Recomendaciones

Por favor, analiza el contenido del archivo adjunto desde S3: {s3_uri}"""
    }
    
    print("="*100)
    print("🧪 TESTING AGENT WITH PDF")
    print("="*100)
    print(f"\n📄 PDF: {s3_uri}")
    print(f"\n💬 Prompt: {payload['prompt'][:200]}...")
    print("\n" + "="*100)
    print("🚀 STARTING AGENT INVOCATION")
    print("="*100 + "\n")
    
    try:
        # Invocar el agente
        response_parts = []
        
        async for event in agent_invocation(payload):
            # Acumular la respuesta
            if isinstance(event, dict):
                # Extraer el texto del evento
                text = None
                if 'text' in event:
                    text = event['text']
                elif 'content' in event:
                    if isinstance(event['content'], list) and len(event['content']) > 0:
                        if isinstance(event['content'][0], dict) and 'text' in event['content'][0]:
                            text = event['content'][0]['text']
                    elif isinstance(event['content'], str):
                        text = event['content']
                
                if text:
                    response_parts.append(text)
            elif isinstance(event, str):
                response_parts.append(event)
        
        # Combinar toda la respuesta
        full_response = ''.join(response_parts)
        
        print("\n\n" + "="*100)
        print("✅ RESPUESTA DEL AGENTE")
        print("="*100)
        print()
        print(full_response)
        print()
        print("="*100)
        print(f"📏 Total de caracteres: {len(full_response)}")
        print("="*100)
        
        # Guardar respuesta en archivo
        output_file = "agent_response.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(full_response)
        
        print(f"\n💾 Respuesta guardada en: {output_file}\n")
        
        return full_response
        
    except Exception as e:
        print(f"\n❌ Error during test: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("\n" + "="*100)
    print("🧪 AGENT FULL TEST - LOCAL EXECUTION")
    print("="*100 + "\n")
    
    # Ejecutar el test
    response = asyncio.run(test_agent())
    
    if response:
        print("\n✅ TEST COMPLETED SUCCESSFULLY\n")
    else:
        print("\n❌ TEST FAILED\n")
