import boto3
import json

# Configuración
region = "us-east-1"
s3_uri = "s3://creditsense-agent-uploads/agent-uploads/53db7c06-c655-4b63-ab4a-c6825056ecde/Flux - EdoFin 2024 para PoC Xami_One.pdf"

# Clientes
textract_client = boto3.client('textract', region_name=region)
s3_client = boto3.client('s3', region_name=region)

def get_file_size_mb(s3_uri: str) -> float:
    """Obtiene el tamaño del archivo en MB desde S3"""
    try:
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        response = s3_client.head_object(Bucket=bucket, Key=key)
        size_bytes = response['ContentLength']
        size_mb = size_bytes / (1024 * 1024)
        
        print(f"📦 File size: {size_mb:.2f} MB")
        return size_mb
    except Exception as e:
        print(f"❌ Could not determine file size: {e}")
        return 0

def extract_text_from_pdf_with_textract(s3_uri: str) -> str:
    """Extrae texto de un PDF usando AWS Textract"""
    try:
        print(f"\n{'='*80}")
        print(f"🚀 Starting Textract extraction")
        print(f"{'='*80}")
        print(f"📄 S3 URI: {s3_uri}")
        
        # Parse S3 URI
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        print(f"🪣 Bucket: {bucket}")
        print(f"🔑 Key: {key}")
        
        # Llamar a Textract para detectar texto del documento
        print(f"\n⏳ Calling Textract API...")
        response = textract_client.detect_document_text(
            Document={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            }
        )
        
        print(f"✅ Textract API call successful")
        print(f"📊 Blocks received: {len(response.get('Blocks', []))}")
        
        # Extraer todo el texto detectado
        extracted_text = []
        line_count = 0
        
        for block in response.get('Blocks', []):
            if block['BlockType'] == 'LINE':
                extracted_text.append(block['Text'])
                line_count += 1
        
        full_text = '\n'.join(extracted_text)
        
        print(f"\n{'='*80}")
        print(f"✅ EXTRACTION SUCCESSFUL")
        print(f"{'='*80}")
        print(f"📝 Lines extracted: {line_count}")
        print(f"📏 Total characters: {len(full_text)}")
        print(f"\n{'='*80}")
        print(f"📄 FIRST 500 CHARACTERS:")
        print(f"{'='*80}")
        print(full_text[:500])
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
    print(f"🧪 TEXTRACT LOCAL TEST")
    print(f"{'='*80}\n")
    
    try:
        # Verificar tamaño del archivo
        file_size = get_file_size_mb(s3_uri)
        
        # Extraer texto
        text = extract_text_from_pdf_with_textract(s3_uri)
        
        # Guardar resultado en archivo
        output_file = "textract_output.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(text)
        
        print(f"💾 Full text saved to: {output_file}")
        print(f"\n✅ TEST COMPLETED SUCCESSFULLY\n")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}\n")
