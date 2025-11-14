import boto3
import io

# Configuración
region = "us-east-1"
s3_uri = "s3://creditsense-agent-uploads/agent-uploads/53db7c06-c655-4b63-ab4a-c6825056ecde/Flux - EdoFin 2024 para PoC Xami_One.pdf"

# Cliente S3
s3_client = boto3.client('s3', region_name=region)

def check_pdf_format(s3_uri: str):
    """Descarga y verifica el formato del PDF"""
    try:
        print(f"\n{'='*80}")
        print(f"🔍 Checking PDF format")
        print(f"{'='*80}")
        
        # Parse S3 URI
        s3_uri_parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = s3_uri_parts[0]
        key = s3_uri_parts[1]
        
        print(f"📥 Downloading file from S3...")
        
        # Descargar archivo
        response = s3_client.get_object(Bucket=bucket, Key=key)
        pdf_content = response['Body'].read()
        
        print(f"✅ Downloaded {len(pdf_content)} bytes")
        
        # Verificar header del PDF
        header = pdf_content[:10]
        print(f"\n📄 PDF Header (first 10 bytes): {header}")
        print(f"📄 PDF Header (hex): {header.hex()}")
        print(f"📄 PDF Header (text): {header.decode('latin-1', errors='ignore')}")
        
        # Verificar si es un PDF válido
        if pdf_content.startswith(b'%PDF'):
            print(f"✅ Valid PDF header detected")
            
            # Extraer versión del PDF
            version_line = pdf_content[:20].decode('latin-1', errors='ignore')
            print(f"📋 PDF Version: {version_line}")
        else:
            print(f"❌ Invalid PDF header - file may be corrupted")
        
        # Verificar si está encriptado
        if b'/Encrypt' in pdf_content:
            print(f"🔒 WARNING: PDF appears to be encrypted")
        else:
            print(f"🔓 PDF is not encrypted")
        
        # Guardar localmente para inspección
        local_file = "downloaded_pdf.pdf"
        with open(local_file, 'wb') as f:
            f.write(pdf_content)
        print(f"\n💾 PDF saved locally as: {local_file}")
        
        # Intentar usar PyPDF2 para más información
        try:
            import PyPDF2
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_content))
            print(f"\n📊 PyPDF2 Analysis:")
            print(f"   Pages: {len(pdf_reader.pages)}")
            print(f"   Encrypted: {pdf_reader.is_encrypted}")
            
            if len(pdf_reader.pages) > 0:
                first_page = pdf_reader.pages[0]
                text = first_page.extract_text()
                print(f"   First page text length: {len(text)} chars")
                if text:
                    print(f"   First 200 chars: {text[:200]}")
                else:
                    print(f"   ⚠️ No text extracted - might be scanned image")
                    
        except ImportError:
            print(f"\n⚠️ PyPDF2 not installed. Install with: pip install PyPDF2")
        except Exception as e:
            print(f"\n❌ PyPDF2 error: {str(e)}")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_pdf_format(s3_uri)
