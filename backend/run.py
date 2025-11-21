import uvicorn
import importlib
import inspect 
from app.core.config import Settings
from app.core.config import Settings
from app.api.v1.api import api_router
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import HTTPException

if __name__ == "__main__":
    print("--- DEBUG INFO ---")
    try:
        main_module = importlib.import_module("main")
        print(f"Ruta del módulo 'main' importado: {inspect.getfile(main_module)}")
        if hasattr(main_module, "app"):
            the_app_object = getattr(main_module, "app")
            print(f"Objeto 'app' encontrado: {the_app_object}")
            print(f"Tipo de 'app': {type(the_app_object)}")
            if callable(the_app_object):
                print("'app' ES CALLABLE.")
            else:
                print("'app' NO ES CALLABLE. ¡PROBLEMA!")
            
            if the_app_object is main_module:
                print("¡ALERTA! El objeto 'app' ES EL MISMO que el módulo 'main'. Esto es incorrecto.")
        else:
            print("El atributo 'app' NO se encontró en el módulo 'main'.")
    except ImportError as e:
        print(f"Error al importar 'main': {e}")
    except Exception as e_gen:
        print(f"Error general durante la depuración: {e_gen}")
    print("--- FIN DEBUG INFO ---")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False
    )