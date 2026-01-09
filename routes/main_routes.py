import sqlite3
import re
from functools import wraps
from datetime import datetime

from flask import render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

from . import main_bp
from models.models import get_db


# ===============================
# 🔐 LOGIN REQUIRED
# ===============================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Debes iniciar sesión para continuar.")
            return redirect(url_for("main.login"))
        return f(*args, **kwargs)
    return decorated_function


# ===============================
# 🛡️ ADMIN REQUIRED
# ===============================
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Debes iniciar sesión.")
            return redirect(url_for("main.login"))

        if session.get("is_admin") != 1:
            flash("No tienes permisos para acceder a esa sección.")
            return redirect(url_for("main.index"))

        return f(*args, **kwargs)
    return decorated_function


# ===============================
# 🏠 HOME / AGREGAR AL CARRITO
# ===============================
@main_bp.route("/", methods=["GET", "POST"])
def index():
    db = get_db()
    productos = db.execute("SELECT * FROM productos").fetchall()
    db.close()

    if request.method == "POST":
        producto_id_raw = request.form.get("producto_id", "").strip()
        if not producto_id_raw.isdigit():
            flash("Producto inválido.")
            return redirect(url_for("main.index"))

        producto_id = int(producto_id_raw)

        try:
            cantidad = int(request.form.get("cantidad", 1))
        except ValueError:
            cantidad = 1
        if cantidad < 1:
            cantidad = 1

        if "carrito" not in session:
            session["carrito"] = []

        item = next((i for i in session["carrito"] if i["id"] == producto_id), None)
        if item:
            item["cantidad"] += cantidad
        else:
            session["carrito"].append({"id": producto_id, "cantidad": cantidad})

        session.modified = True
        flash("Producto agregado al carrito.")
        return redirect(url_for("main.index"))

    return render_template("index.html", productos=productos)


# ===============================
# 🛒 CARRITO
# ===============================
@main_bp.route("/carrito")
def carrito():
    carrito_sesion = session.get("carrito", [])
    if not carrito_sesion:
        return render_template("carrito.html", carrito=[], total=0)

    db = get_db()
    ids = [item["id"] for item in carrito_sesion]
    placeholders = ",".join(["?"] * len(ids))

    productos_db = db.execute(
        f"SELECT * FROM productos WHERE id IN ({placeholders})",
        ids
    ).fetchall()
    db.close()

    productos_por_id = {p["id"]: p for p in productos_db}

    carrito_lista = []
    total = 0.0
    for item in carrito_sesion:
        p = productos_por_id.get(item["id"])
        if not p:
            continue

        subtotal = float(p["precio"]) * int(item["cantidad"])
        total += subtotal

        carrito_lista.append({
            "id": p["id"],
            "nombre": p["nombre"],
            "precio": float(p["precio"]),
            "cantidad": int(item["cantidad"]),
            "imagen": p["imagen"],
            "subtotal": subtotal
        })

    return render_template("carrito.html", carrito=carrito_lista, total=total)


# ❌ QUITAR
@main_bp.route("/carrito/remove/<int:producto_id>", methods=["POST"])
def carrito_remove(producto_id):
    carrito = session.get("carrito", [])
    carrito = [item for item in carrito if item["id"] != producto_id]
    session["carrito"] = carrito
    session.modified = True
    flash("Producto eliminado del carrito.")
    return redirect(url_for("main.carrito"))


# ➕ AUMENTAR
@main_bp.route("/carrito/add/<int:producto_id>", methods=["POST"])
def carrito_add(producto_id):
    carrito = session.get("carrito", [])
    for item in carrito:
        if item["id"] == producto_id:
            item["cantidad"] += 1
            break
    session["carrito"] = carrito
    session.modified = True
    return redirect(url_for("main.carrito"))


# ➖ DISMINUIR
@main_bp.route("/carrito/sub/<int:producto_id>", methods=["POST"])
def carrito_sub(producto_id):
    carrito = session.get("carrito", [])
    for item in carrito:
        if item["id"] == producto_id:
            item["cantidad"] -= 1
            break
    carrito = [item for item in carrito if item["cantidad"] > 0]
    session["carrito"] = carrito
    session.modified = True
    return redirect(url_for("main.carrito"))


# 🧹 VACIAR CARRITO
@main_bp.route("/carrito/vaciar", methods=["POST"])
def carrito_vaciar():
    session.pop("carrito", None)
    session.modified = True
    flash("🧹 Carrito vaciado.")
    return redirect(url_for("main.carrito"))


# ===============================
# 🧾 CHECKOUT (PROTEGIDO)
# ===============================
@main_bp.route("/checkout")
@login_required
def checkout():
    carrito = session.get("carrito", [])
    if not carrito:
        flash("Tu carrito está vacío.")
        return redirect(url_for("main.index"))

    db = get_db()
    ids = [item["id"] for item in carrito]
    placeholders = ",".join(["?"] * len(ids))

    productos_db = db.execute(
        f"SELECT * FROM productos WHERE id IN ({placeholders})",
        ids
    ).fetchall()
    db.close()

    productos_por_id = {p["id"]: p for p in productos_db}

    items = []
    total = 0.0
    for item in carrito:
        p = productos_por_id.get(item["id"])
        if not p:
            continue
        subtotal = float(p["precio"]) * int(item["cantidad"])
        total += subtotal
        items.append({
            "nombre": p["nombre"],
            "precio": float(p["precio"]),
            "cantidad": int(item["cantidad"]),
            "subtotal": subtotal
        })

    return render_template("checkout.html", items=items, total=total)


@main_bp.route("/checkout/confirm", methods=["POST"])
@login_required
def checkout_confirm():
    carrito = session.get("carrito", [])
    if not carrito:
        flash("Tu carrito está vacío.")
        return redirect(url_for("main.index"))

    db = get_db()

    ids = [item["id"] for item in carrito]
    placeholders = ",".join(["?"] * len(ids))

    productos = db.execute(
        f"SELECT id, nombre, precio, stock, imagen FROM productos WHERE id IN ({placeholders})",
        ids
    ).fetchall()

    productos_por_id = {p["id"]: p for p in productos}

    total = 0.0
    detalle = []

    for item in carrito:
        pid = item["id"]
        cantidad = int(item["cantidad"])

        p = productos_por_id.get(pid)
        if not p:
            db.close()
            flash("Un producto del carrito ya no existe.")
            return redirect(url_for("main.carrito"))

        if p["stock"] < cantidad:
            db.close()
            flash(f"No hay stock suficiente para: {p['nombre']}. Disponible: {p['stock']}")
            return redirect(url_for("main.carrito"))

        precio = float(p["precio"])
        subtotal = precio * cantidad
        total += subtotal

        detalle.append({
            "producto_id": pid,
            "nombre": p["nombre"],
            "precio": precio,
            "cantidad": cantidad,
            "subtotal": subtotal,
            "imagen": p["imagen"]
        })

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        cur = db.cursor()

        cur.execute(
            "INSERT INTO pedidos (user_id, fecha, total, estado) VALUES (?, ?, ?, ?)",
            (session["user_id"], fecha, total, "pendiente")
        )
        pedido_id = cur.lastrowid

        for d in detalle:
            cur.execute("""
                INSERT INTO pedido_detalle
                (pedido_id, producto_id, nombre_producto, precio_unitario, cantidad, subtotal, imagen)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                pedido_id,
                d["producto_id"],
                d["nombre"],
                d["precio"],
                d["cantidad"],
                d["subtotal"],
                d["imagen"]
            ))

            cur.execute(
                "UPDATE productos SET stock = stock - ? WHERE id = ?",
                (d["cantidad"], d["producto_id"])
            )

        db.commit()

    except Exception as e:
        db.rollback()
        flash(f"Error al generar el pedido: {e}")
        return redirect(url_for("main.carrito"))
    finally:
        db.close()

    session.pop("carrito", None)
    session.modified = True

    flash("🎉 Pedido creado con éxito.")
    return redirect(url_for("main.mis_pedidos"))


# ===============================
# 👤 MI CUENTA / PEDIDOS USUARIO
# ===============================
@main_bp.route("/mi-cuenta")
@login_required
def mi_cuenta():
    db = get_db()
    user = db.execute(
        "SELECT id, username, email, is_admin FROM usuarios WHERE id = ?",
        (session["user_id"],)
    ).fetchone()
    db.close()
    return render_template("mi_cuenta.html", user=user)


@main_bp.route("/mis-pedidos")
@login_required
def mis_pedidos():
    db = get_db()
    pedidos = db.execute("""
        SELECT id, fecha, total, estado
        FROM pedidos
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()
    db.close()
    return render_template("mis_pedidos.html", pedidos=pedidos)


@main_bp.route("/pedido/<int:pedido_id>")
@login_required
def pedido_detalle(pedido_id):
    db = get_db()

    pedido = db.execute("""
        SELECT id, user_id, fecha, total, estado
        FROM pedidos
        WHERE id = ?
    """, (pedido_id,)).fetchone()

    if not pedido or pedido["user_id"] != session["user_id"]:
        db.close()
        flash("Pedido no encontrado.")
        return redirect(url_for("main.mis_pedidos"))

    items = db.execute("""
        SELECT nombre_producto, precio_unitario, cantidad, subtotal, imagen
        FROM pedido_detalle
        WHERE pedido_id = ?
    """, (pedido_id,)).fetchall()

    db.close()
    return render_template("pedido_detalle.html", pedido=pedido, items=items)


# ===============================
# 👤 REGISTRO
# ===============================
@main_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("Completa todos los campos.")
            return render_template("register.html")

        db = get_db()
        try:
            db.execute(
                "INSERT INTO usuarios (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password))
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("Ese usuario o correo ya existe.")
            return render_template("register.html")
        finally:
            db.close()

        flash("Cuenta creada correctamente. Ahora inicia sesión.")
        return redirect(url_for("main.login"))

    return render_template("register.html")


# ===============================
# 🔐 LOGIN / LOGOUT
# ===============================
@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Completa todos los campos.")
            return render_template("login.html")

        db = get_db()
        user = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["email"] = user["email"]

            try:
                session["is_admin"] = int(user["is_admin"])
            except Exception:
                session["is_admin"] = 0

            session.modified = True
            flash("Bienvenido " + user["username"])

            if session.get("is_admin") == 1:
                return redirect(url_for("main.admin_panel"))

            return redirect(url_for("main.index"))

        flash("Correo o contraseña incorrectos.")
        return render_template("login.html")

    return render_template("login.html")


@main_bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.")
    return redirect(url_for("main.index"))


# ===============================
# 🆕 NOVEDADES / OFERTAS
# ===============================
@main_bp.route("/novedades")
def novedades():
    db = get_db()
    productos = db.execute("SELECT * FROM productos ORDER BY id DESC").fetchall()
    db.close()
    return render_template("novedades.html", productos=productos)


@main_bp.route("/ofertas")
def ofertas():
    db = get_db()
    productos = db.execute("""
        SELECT * FROM productos
        WHERE en_oferta = 1 AND descuento > 0
        ORDER BY id DESC
    """).fetchall()
    db.close()

    lista = []
    for p in productos:
        precio = float(p["precio"])
        descuento = int(p["descuento"])
        precio_oferta = round(precio * (1 - descuento / 100), 2)

        lista.append({
            "id": p["id"],
            "nombre": p["nombre"],
            "descripcion": p["descripcion"],
            "precio": precio,
            "descuento": descuento,
            "precio_oferta": precio_oferta,
            "imagen": p["imagen"]
        })

    return render_template("ofertas.html", productos=lista)


# ===============================
# 🧭 PANEL ADMIN
# ===============================
@main_bp.route("/admin")
@admin_required
def admin_panel():
    db = get_db()

    total_productos = db.execute("SELECT COUNT(*) AS c FROM productos").fetchone()["c"]
    total_usuarios = db.execute("SELECT COUNT(*) AS c FROM usuarios").fetchone()["c"]
    total_ofertas = db.execute("""
        SELECT COUNT(*) AS c
        FROM productos
        WHERE en_oferta = 1 AND descuento > 0
    """).fetchone()["c"]
    sin_stock = db.execute("""
        SELECT COUNT(*) AS c
        FROM productos
        WHERE stock <= 0
    """).fetchone()["c"]

    ultimos = db.execute("""
        SELECT id, nombre, precio, stock, imagen
        FROM productos
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()

    db.close()

    return render_template(
        "admin_panel.html",
        total_productos=total_productos,
        total_usuarios=total_usuarios,
        total_ofertas=total_ofertas,
        sin_stock=sin_stock,
        ultimos=ultimos
    )


# ===============================
# 🧾 ADMIN - PEDIDOS
# ===============================
@main_bp.route("/admin/pedidos")
@admin_required
def admin_pedidos():
    db = get_db()
    pedidos = db.execute("""
        SELECT p.id, p.fecha, p.total, p.estado, u.username, u.email
        FROM pedidos p
        JOIN usuarios u ON u.id = p.user_id
        ORDER BY p.id DESC
    """).fetchall()
    db.close()
    return render_template("admin_pedidos.html", pedidos=pedidos)


@main_bp.route("/admin/pedidos/estado/<int:pedido_id>", methods=["POST"])
@admin_required
def admin_pedido_estado(pedido_id):
    nuevo = request.form.get("estado", "pendiente").strip()
    if nuevo not in ("pendiente", "enviado", "completado", "cancelado"):
        nuevo = "pendiente"

    db = get_db()
    db.execute("UPDATE pedidos SET estado = ? WHERE id = ?", (nuevo, pedido_id))
    db.commit()
    db.close()

    flash("✅ Estado actualizado.")
    return redirect(url_for("main.admin_pedidos"))


# ===============================
# 🛠️ ADMIN - PRODUCTOS (LISTAR)
# ===============================
@main_bp.route("/admin/productos")
@admin_required
def admin_productos():
    q = request.args.get("q", "").strip()
    filtro = request.args.get("filtro", "todos").strip()

    sql = "SELECT * FROM productos WHERE 1=1"
    params = []

    if q:
        sql += " AND (nombre LIKE ? OR descripcion LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like])

    if filtro == "ofertas":
        sql += " AND en_oferta = 1 AND descuento > 0"
    elif filtro == "sin_stock":
        sql += " AND stock <= 0"
    elif filtro == "stock_bajo":
        sql += " AND stock > 0 AND stock <= 5"

    sql += " ORDER BY id DESC"

    db = get_db()
    productos = db.execute(sql, params).fetchall()
    db.close()

    return render_template("admin_productos.html", productos=productos, q=q, filtro=filtro)


# ===============================
# ➕ ADMIN - CREAR PRODUCTO
# ===============================
@main_bp.route("/admin/productos/nuevo", methods=["GET", "POST"])
@admin_required
def admin_producto_nuevo():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        precio = request.form.get("precio", "").strip()
        stock = request.form.get("stock", "").strip()
        imagen = request.form.get("imagen", "").strip()
        imagenes_extra = request.form.get("imagenes_extra", "").strip()
        en_oferta = 1 if request.form.get("en_oferta") == "1" else 0
        descuento = request.form.get("descuento", "0").strip()

        if not nombre or not descripcion or not precio or not stock or not imagen:
            flash("Completa todos los campos obligatorios.")
            return render_template("admin_producto_form.html", modo="nuevo", producto=None)

        try:
            precio = float(precio)
            stock = int(stock)
            descuento = int(descuento) if descuento else 0
        except ValueError:
            flash("Precio, stock y descuento deben ser números válidos.")
            return render_template("admin_producto_form.html", modo="nuevo", producto=None)

        db = get_db()
        db.execute("""
            INSERT INTO productos (nombre, descripcion, precio, stock, imagen, imagenes_extra, en_oferta, descuento)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (nombre, descripcion, precio, stock, imagen, imagenes_extra, en_oferta, descuento))
        db.commit()
        db.close()

        flash("✅ Producto creado.")
        return redirect(url_for("main.admin_productos"))

    return render_template("admin_producto_form.html", modo="nuevo", producto=None)


# ===============================
# ✏️ ADMIN - EDITAR PRODUCTO
# ===============================
@main_bp.route("/admin/productos/editar/<int:producto_id>", methods=["GET", "POST"])
@admin_required
def admin_producto_editar(producto_id):
    db = get_db()
    producto = db.execute("SELECT * FROM productos WHERE id = ?", (producto_id,)).fetchone()

    if not producto:
        db.close()
        flash("Producto no encontrado.")
        return redirect(url_for("main.admin_productos"))

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        precio = request.form.get("precio", "").strip()
        stock = request.form.get("stock", "").strip()
        imagen = request.form.get("imagen", "").strip()
        imagenes_extra = request.form.get("imagenes_extra", "").strip()
        en_oferta = 1 if request.form.get("en_oferta") == "1" else 0
        descuento = request.form.get("descuento", "0").strip()

        if not nombre or not descripcion or not precio or not stock or not imagen:
            db.close()
            flash("Completa todos los campos obligatorios.")
            return render_template("admin_producto_form.html", modo="editar", producto=producto)

        try:
            precio = float(precio)
            stock = int(stock)
            descuento = int(descuento) if descuento else 0
        except ValueError:
            db.close()
            flash("Precio, stock y descuento deben ser números válidos.")
            return render_template("admin_producto_form.html", modo="editar", producto=producto)

        db.execute("""
            UPDATE productos
            SET nombre=?, descripcion=?, precio=?, stock=?, imagen=?, imagenes_extra=?, en_oferta=?, descuento=?
            WHERE id=?
        """, (nombre, descripcion, precio, stock, imagen, imagenes_extra, en_oferta, descuento, producto_id))
        db.commit()
        db.close()

        flash("✅ Producto actualizado.")
        return redirect(url_for("main.admin_productos"))

    db.close()
    return render_template("admin_producto_form.html", modo="editar", producto=producto)


# ===============================
# 🧬 ADMIN - DUPLICAR PRODUCTO
# ===============================
@main_bp.route("/admin/productos/duplicar/<int:producto_id>", methods=["POST"])
@admin_required
def admin_producto_duplicar(producto_id):
    db = get_db()
    p = db.execute("SELECT * FROM productos WHERE id = ?", (producto_id,)).fetchone()

    if not p:
        db.close()
        flash("Producto no encontrado.")
        return redirect(url_for("main.admin_productos"))

    nuevo_nombre = f"{p['nombre']} (copia)"

    db.execute("""
        INSERT INTO productos (nombre, descripcion, precio, stock, imagen, imagenes_extra, en_oferta, descuento)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        nuevo_nombre,
        p["descripcion"],
        p["precio"],
        p["stock"],
        p["imagen"],
        p["imagenes_extra"],
        p["en_oferta"],
        p["descuento"]
    ))
    db.commit()
    db.close()

    flash("✅ Producto duplicado.")
    return redirect(url_for("main.admin_productos"))


# ===============================
# 🔥 ADMIN - MARCAR / QUITAR OFERTA
# ===============================
@main_bp.route("/admin/productos/oferta/<int:producto_id>", methods=["POST"])
@admin_required
def admin_producto_oferta(producto_id):
    descuento_raw = request.form.get("descuento", "0").strip()
    try:
        descuento = int(descuento_raw)
    except ValueError:
        descuento = 0

    descuento = max(0, min(descuento, 90))

    db = get_db()
    db.execute("UPDATE productos SET en_oferta = 1, descuento = ? WHERE id = ?", (descuento, producto_id))
    db.commit()
    db.close()

    flash(f"✅ Oferta aplicada: -{descuento}%")
    return redirect(url_for("main.admin_productos"))


@main_bp.route("/admin/productos/oferta/quitar/<int:producto_id>", methods=["POST"])
@admin_required
def admin_producto_oferta_quitar(producto_id):
    db = get_db()
    db.execute("UPDATE productos SET en_oferta = 0, descuento = 0 WHERE id = ?", (producto_id,))
    db.commit()
    db.close()

    flash("🧹 Oferta eliminada.")
    return redirect(url_for("main.admin_productos"))


# ===============================
# 🗑️ ADMIN - ELIMINAR PRODUCTO
# ===============================
@main_bp.route("/admin/productos/eliminar/<int:producto_id>", methods=["POST"])
@admin_required
def admin_producto_eliminar(producto_id):
    db = get_db()
    db.execute("DELETE FROM productos WHERE id = ?", (producto_id,))
    db.commit()
    db.close()
    flash("🗑️ Producto eliminado.")
    return redirect(url_for("main.admin_productos"))


@main_bp.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    msg_raw = (data.get("message") or "").strip()
    msg = msg_raw.lower()

    if not msg:
        return {"reply": "Escribe tu consulta 🙂", "buttons": []}

    # Guarda "historial" simple en sesión (últimos 10 mensajes)
    hist = session.get("chat_hist", [])
    hist.append(msg_raw[:200])
    session["chat_hist"] = hist[-10:]
    session.modified = True

    # Botones rápidos (siempre disponibles)
    quick_buttons = [
        {"label": "🔥 Ver ofertas", "type": "link", "url": "/ofertas"},
        {"label": "🛒 Ver carrito", "type": "link", "url": "/carrito"},
        {"label": "💬 Contactar", "type": "whatsapp"}
    ]

    # FAQ simple
    faq = {
        "envio": "Hacemos envíos a nivel nacional. Tiempo estimado: 24-72 horas (según ciudad).",
        "envíos": "Hacemos envíos a nivel nacional. Tiempo estimado: 24-72 horas (según ciudad).",
        "pago": "Aceptamos transferencias y pagos contraentrega (según zona).",
        "pagos": "Aceptamos transferencias y pagos contraentrega (según zona).",
        "horario": "Atendemos de lunes a sábado de 9:00 a 18:00.",
        "contacto": "Puedes escribirnos por WhatsApp o al correo soporte@urbanstyle.com.",
        "cambios": "Se aceptan cambios por talla dentro de 3 días (producto en perfecto estado).",
        "devolucion": "Podemos ayudarte con devoluciones por defecto de fábrica. Escríbenos con tu número de pedido."
    }

    for k, v in faq.items():
        if k in msg:
            return {"reply": v, "buttons": quick_buttons}

    # -------------------------
    # ✅ RECOMENDACIONES
    # -------------------------
    def recomendar():
        db = get_db()

        # Si hay carrito, intenta recomendar por palabras del primer producto
        carrito = session.get("carrito", [])
        if carrito:
            first_id = carrito[0].get("id")
            p = db.execute("SELECT nombre FROM productos WHERE id = ?", (first_id,)).fetchone()
            if p:
                palabras = re.findall(r"[a-záéíóúñ]+", p["nombre"].lower())
                palabras = [w for w in palabras if len(w) >= 4][:2]  # 1-2 palabras útiles
                if palabras:
                    like1 = f"%{palabras[0]}%"
                    like2 = f"%{palabras[1]}%" if len(palabras) > 1 else like1
                    recs = db.execute("""
                        SELECT id, nombre, precio, imagen
                        FROM productos
                        WHERE (LOWER(nombre) LIKE ? OR LOWER(nombre) LIKE ?)
                        AND id != ?
                        ORDER BY id DESC
                        LIMIT 5
                    """, (like1, like2, first_id)).fetchall()
                    db.close()
                    if recs:
                        txt = "Te recomiendo estos productos similares a lo que tienes en tu carrito:\n"
                        txt += "\n".join([f"• {r['nombre']} — ${float(r['precio']):.2f}" for r in recs])
                        btns = [{"label": "🛒 Ver carrito", "type": "link", "url": "/carrito"}] + quick_buttons
                        return {"reply": txt, "buttons": btns}

        # Si no hay carrito (o no hubo match), recomienda lo más nuevo
        recs = db.execute("""
            SELECT id, nombre, precio
            FROM productos
            ORDER BY id DESC
            LIMIT 5
        """).fetchall()
        db.close()

        if recs:
            txt = "Te recomiendo estos productos recientes:\n"
            txt += "\n".join([f"• {r['nombre']} — ${float(r['precio']):.2f}" for r in recs])
            return {"reply": txt, "buttons": quick_buttons}

        return {"reply": "Aún no hay productos para recomendar.", "buttons": quick_buttons}

    if any(word in msg for word in ["recomienda", "recomendaciones", "recomendar", "sugerencias"]):
        return recomendar()

    # -------------------------
    # 🔎 BUSCAR por nombre (si escribe algo tipo hoodie/cargo/etc)
    # -------------------------
    db = get_db()
    resultados = db.execute(
        "SELECT nombre, precio FROM productos WHERE LOWER(nombre) LIKE ? LIMIT 5",
        (f"%{msg}%",)
    ).fetchall()
    db.close()

    if resultados:
        lista = "\n".join([f"• {r['nombre']} — ${float(r['precio']):.2f}" for r in resultados])
        return {
            "reply": f"Encontré estos productos:\n{lista}\n\n¿Quieres que te recomiende algo según tu carrito?",
            "buttons": [
                {"label": "✨ Recomiéndame", "type": "send", "text": "recomiendame"},
            ] + quick_buttons
        }

    # Default
    return {
        "reply": "No encontré eso 😅. Prueba con: envíos, pagos, ofertas, contacto o escribe el nombre del producto.",
        "buttons": quick_buttons
    }
