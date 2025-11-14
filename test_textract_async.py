import boto3
import time

# Configuración
region = "us-east-1"
s3_uri = "s3://creditsense-agent-uploads/agent-uploads/53db7c06-c655-4b63-ab4a-c6825056ecde/Flux - EdoFin 2024 para PoC Xami_One.pdf"

# Cliente
textract_client = boto3.client('textract', region_name=region)

def extract_text_async(s3_uri: str) -> str:
    """Extrae texto usando el método asíncrono de Textract"""
    try:
        print(f"\n{'='*80}")
        print(f"🚀 Starting ASYNC Textract extraction")
        print(f"{'='*80}")
        print(f"📄 S3 URI: {s3_uri}")
        
        # Parse S3 URI
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        print(f"🪣 Bucket: {bucket}")
        print(f"🔑 Key: {key}")
        
        # Iniciar el trabajo asíncrono de Textract
        print(f"\n⏳ Starting Textract job...")
        response = textract_client.start_document_text_detection(
            DocumentLocation={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            }
        )
        
        job_id = response['JobId']
        print(f"✅ Job started with ID: {job_id}")
        
        # Esperar a que el trabajo termine
        max_attempts = 60  # 5 minutos máximo
        attempt = 0
        
        print(f"\n⏳ Waiting for job to complete...")
        while attempt < max_attempts:
            time.sleep(5)  # Esperar 5 segundos entre intentos
            attempt += 1
            
            result = textract_client.get_document_text_detection(JobId=job_id)
            status = result['JobStatus']
            
            print(f"   Attempt {attempt}/60, Status: {status}")
            
            if status == 'SUCCEEDED':
                print(f"✅ Job completed successfully!")
                break
            elif status == 'FAILED':
                error_msg = result.get('StatusMessage', 'Unknown error')
                raise Exception(f"Textract job failed: {error_msg}")
        
        if attempt >= max_attempts:
            raise Exception("Textract job timeout - exceeded maximum wait time")
        
        # Recopilar todas las páginas del resultado
        print(f"\n📥 Collecting results...")
        extracted_text = []
        next_token = None
        page_count = 0
        
        while True:
            if next_token:
                result = textract_client.get_document_text_detection(
                    JobId=job_id,
                    NextToken=next_token
                )
            
            page_count += 1
            print(f"   Processing page {page_count}...")
            
            for block in result.get('Blocks', []):
                if block['BlockType'] == 'LINE':
                    extracted_text.append(block['Text'])
            
            next_token = result.get('NextToken')
            if not next_token:
                break
        
        full_text = '\n'.join(extracted_text)
        
        print(f"\n{'='*80}")
        print(f"✅ EXTRACTION SUCCESSFUL")
        print(f"{'='*80}")
        print(f"📝 Lines extracted: {len(extracted_text)}")
        print(f"📏 Total characters: {len(full_text)}")
        print(f"📄 Pages processed: {page_count}")
        print(f"\n{'='*80}")
        print(f"📄 FIRST 1000 CHARACTERS:")
        print(f"{'='*80}")
        print(full_text[:1000])
        print(f"\n{'='*80}")
        print(f"📄 LAST 500 CHARACTERS:")
        print(f"{'='*80}")
        print(full_text[-500:])
        print(f"{'='*80}\n")
        
        return full_text
        
    except Exception as e:
        print(f"\n{'='*80}")
        print(f"❌ ERROR")
        print(f"{'='*80}")
        print(f"Error: {str(e)}")
        print(f"{'='*80}\n")
        import traceback
        traceback.print_exc()
        raise

if __name__ == "__main__":
    print(f"\n{'='*80}")
    print(f"🧪 TEXTRACT ASYNC TEST")
    print(f"{'='*80}\n")
    
    try:
        # Extraer texto
        text = extract_text_async(s3_uri)
        
        # Guardar resultado en archivo
        output_file = "textract_async_output.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(text)
        
        print(f"💾 Full text saved to: {output_file}")
        print(f"\n✅ TEST COMPLETED SUCCESSFULLY\n")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}\n")
