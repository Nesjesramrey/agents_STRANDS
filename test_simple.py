import asyncio
import sys
import os
import boto3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent_1 import agent_invocation

def check_s3_file_exists(s3_uri: str) -> bool:
    """Verifica si el archivo existe en S3"""
    try:
        s3_client = boto3.client('s3', region_name='us-east-1')
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        s3_client.head_object(Bucket=bucket, Key=key)
        return True
    except Exception as e:
        print(f"❌ Error: El archivo no existe en S3 o no es accesible")
        print(f"   URI: {s3_uri}")
        print(f"   Error: {str(e)}")
        return False

async def test_agent():
    # Usar un archivo que exista en S3
    s3_uri = "s3://creditsense-agent-uploads/agent-uploads/683771b0-4a01-47d8-91d9-a51bbb829cee/Alegra - Estado de resultados - 13-11-2025.pdf"
    
    print("\n" + "="*100)
    print("INICIANDO TEST DEL AGENTE")
    print("="*100 + "\n")
    
    # Verificar que el archivo existe antes de continuar
    print("Verificando que el archivo existe en S3...")
    if not check_s3_file_exists(s3_uri):
        print("\n❌ TEST ABORTADO: El archivo no existe en S3\n")
        return None
    
    print("✅ Archivo encontrado en S3\n")
    
    # Solo enviar el URI, el agente usará su prompt por defecto
    payload = {
        "prompt": s3_uri
    }
    
    print("="*100)
    print("INVOCANDO AGENTE")
    print("="*100 + "\n")
    
    response_parts = []
    
    try:
        async for event in agent_invocation(payload):
            # Debug: mostrar estructura del evento
            print(f"\nDEBUG - Event type: {type(event)}")
            print(f"DEBUG - Event keys: {event.keys() if isinstance(event, dict) else 'N/A'}")
            if isinstance(event, dict):
                print(f"DEBUG - Event content: {str(event)[:200]}")
            
            if isinstance(event, dict):
                text = None
                
                # Intentar diferentes estructuras de evento
                if 'text' in event:
                    text = event['text']
                elif 'content' in event:
                    content = event['content']
                    if isinstance(content, list) and len(content) > 0:
                        if isinstance(content[0], dict) and 'text' in content[0]:
                            text = content[0]['text']
                        elif isinstance(content[0], str):
                            text = content[0]
                    elif isinstance(content, str):
                        text = content
                elif 'delta' in event:
                    # Formato de streaming delta
                    delta = event['delta']
                    if isinstance(delta, dict) and 'text' in delta:
                        text = delta['text']
                    elif isinstance(delta, str):
                        text = delta
                
                if text:
                    response_parts.append(text)
                    print(text, end='', flush=True)  # Mostrar en tiempo real
            elif isinstance(event, str):
                response_parts.append(event)
                print(event, end='', flush=True)
        
        full_response = ''.join(response_parts)
        
        print("\n" + "="*100)
        print("RESPUESTA DEL AGENTE")
        print("="*100 + "\n")
        print(full_response)
        print("\n" + "="*100)
        print(f"Total de caracteres: {len(full_response)}")
        print("="*100 + "\n")
        
        with open("respuesta_final.txt", 'w', encoding='utf-8') as f:
            f.write(full_response)
        
        print("Respuesta guardada en: respuesta_final.txt\n")
        
        return full_response
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_agent())
