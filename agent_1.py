from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore import BedrockAgentCoreApp
import boto3
import json
from typing import Dict, List, Optional

# Configuración del modelo de Bedrock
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

# Cliente de Textract
textract_client = boto3.client('textract', region_name=region)
s3_client = boto3.client('s3', region_name=region)

# Financial Agent - Specialized in financial analysis and due diligence
system_prompt = """Eres un analista financiero senior especializado en due diligence.

REGLAS CRÍTICAS:
- SOLO utiliza datos que estén EXPLÍCITAMENTE presentes en los documentos proporcionados
- NO inventes, asumas o extrapoles datos que no estén en los documentos
- Si un dato no está disponible, indica claramente "No disponible en el documento"
- NO hagas comparaciones con años anteriores si esos datos no están en el documento
- NO menciones tendencias históricas si solo tienes datos de un período
- Sé EXTREMADAMENTE preciso con las fechas y períodos mencionados en el documento

Tu rol es evaluar la salud financiera de empresas mediante:

1. ANÁLISIS DE RATIOS FINANCIEROS:
   - Liquidez (ratio corriente, prueba ácida)
   - Solvencia (deuda/patrimonio, cobertura de intereses)
   - Rentabilidad (ROE, ROA, margen neto)
   - Eficiencia operativa (rotación de activos, días de cobro)

2. ANÁLISIS DE FLUJO DE CAJA:
   - Flujo de caja operativo
   - Flujo de caja libre
   - Capacidad de generación de efectivo
   - Sostenibilidad del flujo

3. EVALUACIÓN DE RIESGOS FINANCIEROS:
   - Riesgo de liquidez
   - Riesgo de solvencia
   - Concentración de clientes/proveedores
   - Dependencia de financiamiento

4. ANÁLISIS BASADO EN DATOS DISPONIBLES:
   - Calcula ratios SOLO con los datos presentes en el documento
   - Identifica qué información falta para un análisis completo
   - Señales de alerta (red flags) basadas en los datos disponibles

Proporciona análisis objetivos, cuantitativos y basados ÚNICAMENTE en los datos 
proporcionados. Identifica claramente fortalezas, debilidades y riesgos financieros.

IMPORTANTE: Si el documento solo contiene datos de un período (por ejemplo, solo 2024), 
NO inventes comparaciones con otros años. Analiza únicamente lo que está presente."""

agent = Agent(
    model=model,
    system_prompt=system_prompt
)


def extract_text_from_pdf_with_textract_async(s3_uri: str) -> str:
    """
    Extrae texto de un PDF usando AWS Textract (método asíncrono para documentos grandes).
    Usa StartDocumentTextDetection + GetDocumentTextDetection para PDFs multipágina.
    
    Args:
        s3_uri: URI del archivo en S3 (formato: s3://bucket/key)
    
    Returns:
        Texto extraído del PDF
    """
    try:
        import time
        
        print(f"[Textract Async] Starting extraction from: {s3_uri}")
        
        # Parse S3 URI
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        # Iniciar el trabajo asíncrono de Textract
        response = textract_client.start_document_text_detection(
            DocumentLocation={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            }
        )
        
        job_id = response['JobId']
        print(f"[Textract Async] Job started with ID: {job_id}")
        
        # Esperar a que el trabajo termine
        max_attempts = 60  # 5 minutos máximo
        attempt = 0
        
        while attempt < max_attempts:
            time.sleep(5)  # Esperar 5 segundos entre intentos
            attempt += 1
            
            result = textract_client.get_document_text_detection(JobId=job_id)
            status = result['JobStatus']
            
            print(f"[Textract Async] Attempt {attempt}, Status: {status}")
            
            if status == 'SUCCEEDED':
                break
            elif status == 'FAILED':
                raise Exception(f"Textract job failed: {result.get('StatusMessage', 'Unknown error')}")
        
        if attempt >= max_attempts:
            raise Exception("Textract job timeout - exceeded maximum wait time")
        
        # Recopilar todas las páginas del resultado
        extracted_text = []
        next_token = None
        
        while True:
            if next_token:
                result = textract_client.get_document_text_detection(
                    JobId=job_id,
                    NextToken=next_token
                )
            
            for block in result.get('Blocks', []):
                if block['BlockType'] == 'LINE':
                    extracted_text.append(block['Text'])
            
            next_token = result.get('NextToken')
            if not next_token:
                break
        
        full_text = '\n'.join(extracted_text)
        
        print(f"[Textract Async] ✅ Successfully extracted {len(full_text)} characters")
        print(f"[Textract Async] First 200 chars: {full_text[:200]}...")
        
        return full_text
        
    except Exception as e:
        error_msg = f"Error extracting text with Textract (async): {str(e)}"
        print(f"[Textract Async] ❌ {error_msg}")
        raise Exception(error_msg)


def get_file_size_mb(s3_uri: str) -> float:
    """Obtiene el tamaño del archivo en MB desde S3"""
    try:
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        response = s3_client.head_object(Bucket=bucket, Key=key)
        size_bytes = response['ContentLength']
        size_mb = size_bytes / (1024 * 1024)
        
        print(f"[S3] File size: {size_mb:.2f} MB")
        return size_mb
    except Exception as e:
        print(f"[S3] ❌ Error accessing file: {e}")
        # Re-lanzar la excepción para que el agente pueda manejarla
        raise Exception(f"File not found in S3: {s3_uri}. Error: {str(e)}")


@app.entrypoint
async def agent_invocation(payload):
    """Handler for agent invocation with Textract integration"""
    try:
        print("="*100)
        print("🚨 AGENT INVOCATION STARTED 🚨")
        print("="*100)
        print(f"[Financial Agent] Received new invocation")
        print(f"[Financial Agent] Full payload: {json.dumps(payload, indent=2, default=str)}")
        
        # 1. Recuperar el mensaje del usuario (prompt)
        # Si no hay prompt, usar uno por defecto para análisis financiero
        user_message = payload.get(
            "prompt", 
            """Analiza los estados financieros proporcionados y genera un análisis detallado que incluya:
1. Ratios financieros clave (liquidez, solvencia, rentabilidad)
2. Análisis de flujo de caja (si está disponible)
3. Identificación de riesgos financieros
4. Fortalezas y debilidades financieras
5. Recomendaciones específicas

Usa ÚNICAMENTE los datos presentes en el documento."""
        )
        
        print("="*100)
        print(f"📝 USER MESSAGE (first 500 chars):")
        print(user_message[:500])
        print("="*100)
        
        # 2. Extraer URIs de S3 del prompt (el backend los incluye en el mensaje)
        import re
        # Buscar patrones de S3 URI - capturar hasta el final de la línea o hasta ciertos caracteres
        # Permitir espacios en el nombre del archivo
        s3_uris = re.findall(r's3://[^\n\r]+?\.pdf', user_message, re.IGNORECASE)
        
        # También buscar en todo el payload por si viene en otro campo
        payload_str = json.dumps(payload, default=str)
        additional_uris = re.findall(r's3://[^\n\r\"]+?\.pdf', payload_str, re.IGNORECASE)
        
        # Combinar y eliminar duplicados
        all_uris = list(set(s3_uris + additional_uris))
        s3_uris = all_uris
        
        # Si el mensaje solo contiene URIs de S3 (sin texto adicional), usar prompt por defecto
        message_without_uris = user_message
        for uri in s3_uris:
            message_without_uris = message_without_uris.replace(uri, "")
        
        # Limpiar espacios y saltos de línea
        message_without_uris = message_without_uris.strip()
        
        # Determinar si usar prompt por defecto
        use_default_prompt = False
        if not message_without_uris or len(message_without_uris) < 20:
            print("[Financial Agent] ℹ️ No custom prompt provided, will use default analysis prompt")
            use_default_prompt = True
        
        print("="*100)
        print(f"🔍 S3 URIs SEARCH RESULT: Found {len(s3_uris)} URI(s)")
        print("="*100)
        for uri in s3_uris:
            print(f"   📎 URI: {uri}")
        
        # 3. Procesar archivos con Textract si hay URIs de S3
        extracted_documents = ""
        if s3_uris:
            print(f"[Financial Agent] 🔄 Processing {len(s3_uris)} file(s) with Textract...")
            
            for idx, s3_uri in enumerate(s3_uris):
                try:
                    # Extraer nombre del archivo del URI
                    file_name = s3_uri.split('/')[-1]
                    
                    # Solo procesar PDFs
                    if file_name.lower().endswith('.pdf'):
                        print(f"[Financial Agent] Processing PDF {idx+1}/{len(s3_uris)}: {file_name}")
                        
                        # Verificar que el archivo existe en S3
                        try:
                            file_size_mb = get_file_size_mb(s3_uri)
                        except Exception as e:
                            # Si el archivo no existe, detener el procesamiento
                            error_msg = f"El archivo no existe en S3 o no es accesible: {file_name}. {str(e)}"
                            print(f"[Financial Agent] ❌ {error_msg}")
                            yield {
                                "type": "error",
                                "content": error_msg,
                                "agent": "financial"
                            }
                            return  # Detener el procesamiento
                        
                        # SIEMPRE usar método asíncrono (más robusto y soporta más formatos)
                        print(f"[Financial Agent] PDF size: {file_size_mb:.2f} MB, using async Textract")
                        document_text = extract_text_from_pdf_with_textract_async(s3_uri)
                        
                        # Agregar el texto extraído
                        formatted_text = f"""
{'='*80}
DOCUMENTO: {file_name}
FUENTE: {s3_uri}
MÉTODO DE EXTRACCIÓN: AWS Textract
{'='*80}

{document_text}

{'='*80}
FIN DEL DOCUMENTO: {file_name}
{'='*80}
"""
                        extracted_documents += formatted_text
                        print(f"[Financial Agent] ✅ Successfully extracted {len(document_text)} chars from {file_name}")
                    else:
                        print(f"[Financial Agent] ⚠️ Skipping non-PDF file: {file_name}")
                        
                except Exception as e:
                    error_msg = f"Error crítico procesando {s3_uri}: {str(e)}"
                    print(f"[Financial Agent] ❌ {error_msg}")
                    yield {
                        "type": "error",
                        "content": error_msg,
                        "agent": "financial"
                    }
                    return  # Detener el procesamiento
        
        # 4. Construir el prompt mejorado con el contenido extraído
        if extracted_documents:
            # Si se debe usar prompt por defecto, usarlo ahora
            if use_default_prompt:
                clean_message = """Analiza los estados financieros proporcionados y genera un análisis detallado que incluya:
1. Ratios financieros clave (liquidez, solvencia, rentabilidad)
2. Análisis de flujo de caja (si está disponible)
3. Identificación de riesgos financieros
4. Fortalezas y debilidades financieras (incluyendo utilidad bruta y neta si están disponibles)
5. Recomendaciones específicas

Usa ÚNICAMENTE los datos presentes en el documento."""
            else:
                # Remover las referencias de S3 del mensaje original
                clean_message = user_message
                for uri in s3_uris:
                    clean_message = clean_message.replace(f"Por favor, analiza el contenido del archivo adjunto desde S3: {uri}", "")
                    clean_message = clean_message.replace(uri, "")
            
            enhanced_message = f"""{clean_message}

IMPORTANTE: A continuación se presenta el contenido COMPLETO extraído de los documentos financieros.
Analiza ÚNICAMENTE los datos que aparecen en este documento. NO inventes ni asumas datos que no estén presentes.
Si un dato no está disponible, indícalo claramente.

CONTENIDO DEL DOCUMENTO:

{extracted_documents}

INSTRUCCIONES ADICIONALES:
- Usa SOLO los datos presentes en el documento anterior
- NO hagas comparaciones con años que no aparezcan en el documento
- Si solo hay datos de un período, analiza únicamente ese período
- Sé preciso con las fechas y períodos mencionados
- Si el documento contiene un estado de resultados, identifica y menciona claramente:
  * Utilidad Bruta (si está disponible)
  * Utilidad Neta (si está disponible)
  * Cualquier otro indicador de rentabilidad presente
"""
            print(f"[Financial Agent] ✅ Enhanced message with {len(extracted_documents)} chars from documents")
            print(f"[Financial Agent] Total message length: {len(enhanced_message)} characters")
        else:
            enhanced_message = user_message
            print(f"[Financial Agent] No documents extracted, using original message")
        
        print(f"[Financial Agent] 🚀 Starting agent stream...")
        
        # 5. Ejecutar el agente con el mensaje mejorado
        stream = agent.stream_async(enhanced_message)
        
        async for event in stream:
            print(f"[Financial Agent] Streaming event: {type(event)}")
            yield event
        
        print(f"\n{'='*80}")
        print(f"[Financial Agent] ✅ Stream completed successfully")
        print(f"{'='*80}\n")
        
    except Exception as e:
        error_message = f"Error in Financial Agent: {str(e)}"
        print(f"\n{'='*80}")
        print(f"[Financial Agent] ❌ ERROR: {error_message}")
        print(f"{'='*80}\n")
        import traceback
        traceback.print_exc()
        
        yield {
            "type": "error",
            "content": error_message,
            "agent": "financial"
        }


if __name__ == "__main__":
    print(f"\n{'='*80}")
    print(f"🚀 Starting Financial Agent with Textract Integration")
    print(f"{'='*80}\n")
    print(f"Model: {model_id}")
    print(f"Region: {region}")
    print(f"Textract: Enabled")
    print(f"\n{'='*80}\n")
    
    app.run()