"""Palabras vacías y diccionario español → inglés (casi todas las skills están escritas en inglés)."""

VACIAS = set("""
a al algo alguna algun ante asi aqui ahi bien bueno cada como con contra cual cuando de del desde
donde dos el ella ellas ello ellos en entre era eres es esa esas ese eso esos esta estas este esto estos
estoy fue ha haber hace haces hacer haz has hay he hola la las le les lo los mas me mi mis mucho muy
nada ni no nos o ok okay otra otro para pero poco por porque pues que quiero quisiera favor puedes
podrias se ser si sin sobre son su sus tambien te tengo ti tu tus un una uno unos unas ya yo vale
listo dale gracias perfecto continua continuar sigue seguir sigamos continuemos genial excelente
ahora luego despues antes otra vez mismo misma esa eso hecho hazlo vamos va ver mira oye porfa pls
the and for with this that you your from into are was use using when what how can will
""".split())

# prefijo sin tildes → palabras que usan las skills
ES_EN = {
    "disen": "design ui visual", "redisen": "redesign design", "pagin": "page website web landing",
    "sitio": "website site web", "inicio": "landing home hero", "portada": "landing hero cover",
    "panel": "dashboard admin panel", "tablero": "dashboard board", "admin": "admin dashboard",
    "juego": "game", "videojuego": "game", "plataforma": "platformer platform", "nivel": "level",
    "personaje": "character player", "enemig": "enemy", "presentac": "presentation slides deck pptx",
    "diapositiv": "slides deck pptx", "clase": "class lesson slides", "diagram": "diagram architecture flow",
    "arquitect": "architecture", "flujo": "flow workflow", "animac": "animation motion transition",
    "animar": "animation motion", "anima": "animation motion", "desplaz": "scroll", "transic": "transition animation",
    "logo": "logo brand identity", "marca": "brand identity logo", "identidad": "identity brand",
    "afiche": "poster", "cartel": "poster", "imagen": "image", "foto": "image photo", "ilustrac": "illustration",
    "dibujo": "drawing illustration", "despleg": "deploy deployment", "desplieg": "deploy deployment",
    "servidor": "server", "segur": "security", "vulnerab": "security vulnerability", "auditor": "audit review",
    "revis": "review", "documento": "document docx", "informe": "report document docx", "carta": "letter document",
    "oficio": "letter document", "cartas": "card cards", "excel": "excel spreadsheet xlsx", "hoja": "spreadsheet",
    "grafic": "chart graph visualization", "estadist": "statistics chart", "metric": "metrics chart kpi",
    "formulario": "form", "pantalla": "screen ui", "interfaz": "interface ui", "boton": "button",
    "color": "color palette", "paleta": "palette color", "tipograf": "typography font", "fuente": "font typography",
    "estilo": "style", "bonit": "beautiful polish premium", "feo": "ugly redesign polish", "generic": "generic slop",
    "mejor": "improve polish", "prueba": "test testing", "probar": "test", "captura": "screenshot",
    "manual": "manual documentation", "investig": "research", "busca": "search research",
    "navegador": "browser", "subtitul": "captions subtitles", "musica": "music audio", "sonido": "audio sound",
    "isometr": "isometric", "arte": "art", "generativ": "generative", "agente": "agent",
    "asistente": "assistant agent", "convert": "convert", "pasa": "convert", "pasar": "convert",
    "extrae": "extract", "celular": "mobile", "movil": "mobile app", "codigo": "code", "correo": "email",
    "comunicad": "communication announcement", "repo": "repository github", "enlace": "url web",
    "pdf": "pdf", "word": "word docx document", "commit": "commit git", "push": "push git",
    "plantilla": "template", "tema": "theme", "oscur": "dark", "claro": "light", "efecto": "effect",
    "fisica": "physics", "colision": "collision physics", "salto": "jump", "saltar": "jump",
    "multijugador": "multiplayer", "camara": "camera", "inventario": "inventory", "partida": "save game",
    "mapa": "map tilemap", "sprite": "sprite", "particula": "particles", "sombreador": "shader",
    "invitac": "invitation event", "evento": "event", "portafol": "portfolio", "aplicac": "application app",
    "escritorio": "desktop", "red": "network", "datos": "data", "proyecto": "project",
    "tocar": "touch tap target", "tactil": "touch tap target", "arrastr": "drag gesture", "sombra": "shadow elevation",
    "vaci": "empty", "cargando": "loading skeleton", "contrast": "contrast", "unir": "merge combine",
    "tamano": "size", "minim": "minimum", "espaci": "spacing whitespace", "margen": "margin spacing",
    "jerarqu": "hierarchy", "curva": "easing curve", "durar": "duration", "duraci": "duration", "veloc": "speed duration",
    "resorte": "spring", "letra": "font typography", "tarjeta": "card", "tabla": "table", "menu": "menu navigation",
    "error": "error", "accesib": "accessibility contrast", "teclado": "keyboard focus", "foco": "focus",
    "responsiv": "responsive breakpoint", "generad": "generated ai slop", "ia": "ai slop generated",
    # programación en general
    "contrasen": "password", "clave": "password key secret", "sesion": "session login", "ingres": "login signin",
    "usuari": "user", "permis": "permission authorization", "cifra": "encryption", "peticion": "request", "consulta": "query",
    "respuesta": "response", "limit": "limit rate", "cache": "cache", "memoria": "memory", "cola": "queue", "mensaj": "message",
    "hilo": "thread", "concurren": "concurrency", "bloque": "block lock", "transaccion": "transaction", "indice": "index",
    "tablas": "table", "migra": "migration", "respald": "backup", "copia": "copy backup", "reintent": "retry backoff",
    "espera": "wait delay timeout", "fall": "fail failure error", "arregl": "fix repair", "depura": "debug", "rendimiento": "performance",
    "lento": "slow performance", "rapid": "fast speed performance", "optimiz": "optimize optimization", "reduc": "reduce smaller",
    "contenedor": "container docker", "nube": "cloud", "version": "version release", "lanza": "launch release", "publica": "publish release",
    "rama": "branch", "historial": "history", "borra": "delete remove", "elimin": "delete remove", "guarda": "save store",
    "archivo": "file", "carpeta": "folder directory", "ruta": "path route", "entrada": "input", "salida": "output exit",
    "variable": "variable", "funcion": "function", "clases": "class", "objeto": "object", "lista": "list", "cadena": "string",
    "ejemplo": "example", "instruccion": "instruction prompt", "modelo": "model", "aprend": "learn", "evalua": "evaluate evaluation",
    "vigil": "monitoring", "registro": "log logging", "alerta": "alert", "traduc": "translate localization", "idioma": "language locale",
    "negocio": "business", "cliente": "customer client", "precio": "price pricing", "venta": "sales", "factura": "invoice",
    "presupuest": "budget", "reunion": "meeting", "resum": "summary summarize", "redact": "write writing", "texto": "text copy",
    "titul": "title heading", "parrafo": "paragraph", "columna": "column", "fila": "row", "celda": "cell", "firma": "signature",
    "video": "video", "grabar": "record capture", "cortar": "cut trim", "voz": "voice speech", "altern": "alternative alt",
    "ventana": "window dialog modal", "dialogo": "dialog modal", "atrap": "trap", "vibra": "shake haptic", "tembl": "shake",
    "golpe": "hit impact", "enemigo": "enemy", "vida": "health", "punto": "point score", "aleator": "random procedural",
    "luz": "light lighting", "material": "material", "malla": "mesh", "suelo": "ground floor", "gravedad": "gravity",
    "pagina": "page pagination", "pasos": "steps workflow", "plan": "plan planning", "decid": "decision decide", "riesgo": "risk",
    "objetivo": "goal objective", "habito": "habit", "sueno": "sleep", "comida": "food nutrition meal", "ejercicio": "exercise workout",
}
