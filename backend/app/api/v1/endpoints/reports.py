from fastapi import APIRouter, Depends, HTTPException
from app.db.session import Session, get_db
import logging
from app.schemas.report import ReportConfig
from app.services.reports_service import generate_report as generate_report_service
from fastapi.responses import Response
from datetime import datetime
from typing import Optional
from app.services.audit_service import AuditService
from app.models.user import User
from app.core.security import get_current_user, get_user_id
from app.db.session import get_db

from PyPDF2 import PdfReader, PdfWriter  # 📌 Añadido para proteger PDF
import io  # 📌 Añadido para manejar archivos en memoria

router = APIRouter()

@router.post("/generate")
async def generate_report(
    request: ReportConfig,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_user_id)
):
    """
    Endpoint para generar un reporte.
    """
    logging.info("Recibida petición POST en /reports/generate")
    logging.info(f"Type of report: {request.type}")
    logging.info(f"Report dates: From {request.start_date} to {request.end_date}")
    logging.info(f"Sensors included: {request.sensors}")
    logging.info(f"Include alarms: {request.include_alarms}")
    logging.info(f"Include audit trail: {request.include_audit_trail}")
    logging.info(f"Received data: {request.model_dump()}")
 
 
    try:
        # ✅ Verifica el usuario autenticado
        user = await AuditService.get_user_by_id(db, current_user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        # 1. Llamamos al servicio que genera el PDF (sin cambios)
        pdf = await generate_report_service(request)
        logging.info("Report generated successfully.")

        # 2. Convertimos los bytes en un PDF legible por PyPDF2
        reader = PdfReader(io.BytesIO(pdf))
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)

        # 3. Aplicamos una contraseña (puede ser una fija o venir del usuario)
        password = user.email  # necesito usuario current user para obtener el password
        writer.encrypt(
           password,
            owner_password="PasswordAdmin", 
            permissions_flag=(
        4 + 8 + 16 + 32 
    )

        )


        # 4. Escribimos el PDF protegido en memoria
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)

        logging.info("PDF protected successfully.")
        logging.info("Iniciando save audit log")

        #5. Registrar evento de generación de reporte
        AuditService.log_event(
            db=db,
            user_id=user.id,
            event_type="REPORT_GENERATION",
            details={
                "user_username": user.username,
                "email": user.email,
                "role": user.role,
                "report_type": request.type,
                "start_date": request.start_date.isoformat(),
                "end_date": request.end_date.isoformat(),
                "sensors": request.sensors,
                "include_alarms": request.include_alarms,
                "include_audit_trail": request.include_audit_trail
            }
        )

        # 6. Retornamos el nuevo PDF cifrado
        return Response(
            content=output.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=report.pdf"}
        )
    
    except Exception as e:
        logging.error(f"Error generating report: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
