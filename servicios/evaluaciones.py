# evaluaciones.py
from flask import Blueprint, request, jsonify
from db import get_connection
from logger import log_event
import time

evaluaciones_bp = Blueprint("evaluaciones", __name__)
SERVICE = "continental.edu.pe/soa/evaluaciones-service"

# ===========================
# LISTAR CURSOS MATRICULADOS
# ===========================
@evaluaciones_bp.route("/cursos/<string:codigo_estudiante>", methods=["GET"])
def cursos_matriculados(codigo_estudiante):
    inicio = time.time()
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT c.codigo AS codigo_curso, c.nombre AS curso
            FROM matriculas m
            JOIN estudiantes e ON m.estudiante_id = e.id
            JOIN cursos c ON m.curso_id = c.id
            WHERE e.codigo = %s
        """, (codigo_estudiante,))
        cursos = cursor.fetchall()

        log_event(SERVICE, "INFO", "GET", f"Cursos matriculados de {codigo_estudiante}", inicio)
        return jsonify({"status": "success", "data": cursos}), 200
    except Exception as e:
        log_event(SERVICE, "ERROR", "GET", f"Error al obtener cursos: {e}", inicio)
        return jsonify({"status": "error", "message": "Error al obtener cursos"}), 500
    finally:
        if conn:
            cursor.close()
            conn.close()

# ===========================
# REGISTRAR EVALUACIÓN (POST)
# ===========================
@evaluaciones_bp.route("/", methods=["POST"])
def registrar_evaluacion():
    inicio = time.time()
    data = request.get_json() or {}
    codigo_estudiante = data.get("codigo_estudiante")
    codigo_curso = data.get("codigo_curso")
    nota = data.get("nota")

    if not all([codigo_estudiante, codigo_curso, nota]):
        log_event(SERVICE, "WARNING", "POST", "Datos incompletos para evaluación", inicio)
        return jsonify({"status": "error", "message": "Faltan datos obligatorios"}), 400

    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Obtener IDs reales
        cursor.execute("SELECT id FROM estudiantes WHERE codigo = %s", (codigo_estudiante,))
        est = cursor.fetchone()
        cursor.execute("SELECT id FROM cursos WHERE codigo = %s", (codigo_curso,))
        cur = cursor.fetchone()

        if not est or not cur:
            return jsonify({"status": "error", "message": "Estudiante o curso no encontrados"}), 400

        # Insertar correctamente con nombres válidos
        cursor.execute("""
            INSERT INTO evaluaciones (estudiante_id, curso_id, nota)
            VALUES (%s, %s, %s)
        """, (est[0], cur[0], nota))
        conn.commit()

        log_event(SERVICE, "INFO", "POST", f"Evaluación registrada: {codigo_estudiante}-{codigo_curso}", inicio)
        return jsonify({"status": "success", "message": "Evaluación registrada correctamente"}), 201

    except Exception as e:
        conn.rollback()
        log_event(SERVICE, "ERROR", "POST", f"Error al registrar evaluación: {e}", inicio)
        return jsonify({"status": "error", "message": f"Error al registrar evaluación: {e}"}), 500
    finally:
        if conn:
            cursor.close()
            conn.close()
@evaluaciones_bp.route("/evaluaciones")
def listar_evaluaciones_html():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT e.id, e.codigo, est.nombre AS estudiante, c.nombre AS curso, e.nota
        FROM evaluaciones e
        JOIN estudiantes est ON e.estudiante_id = est.id
        JOIN cursos c ON e.curso_id = c.id
        ORDER BY e.id DESC
    """)
    evaluaciones = cursor.fetchall()
    conn.close()
    return render_template("evaluaciones.html", evaluaciones=evaluaciones)
