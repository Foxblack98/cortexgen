"""Modelos Pydantic (SSOT) unificando Pedagogía por Competencias y Lógica Formal de Dominio."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator

from cortexgen.core.validators import (
    extraer_datos_requeridos,
    validar_alcance_metodologia,
    validar_alineamiento_constructivo,
    validar_cronograma,
    validar_logica_dominio,
    validar_ra,
)

FormatosSalida = Literal["libro_publicable", "plan_codigo", "conocimiento_kb", "todas"]
FormatoPedagogico = Literal["manual_sesiones", "libro_didactico", "guia_practica"]
TipoInstrumento = Literal["rubrica_analitica", "lista_cotejo", "coevaluacion", "ticket_salida"]


def _recolectar_textos(obj: Any) -> list[str]:
    """Recolecta recursivamente todos los strings de una estructura anidada."""
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, list):
        out: list[str] = []
        for item in obj:
            out.extend(_recolectar_textos(item))
        return out
    if isinstance(obj, dict):
        out = []
        for val in obj.values():
            out.extend(_recolectar_textos(val))
        return out
    return []


# --- MODELOS DE LÓGICA DE DOMINIO (PARA LLM DE CÓDIGO Y MÁQUINA) ---


class EntidadDominio(BaseModel):
    nombre: str = Field(..., min_length=1)
    descripcion: str = Field(..., min_length=1)
    atributos: list[str] = Field(..., min_length=1)
    invariantes: list[str] = Field(default_factory=list)


class ReglaNegocio(BaseModel):
    id: str = Field(..., min_length=1, description="Identificador único, ej: RN-01")
    nombre: str = Field(..., min_length=1)
    condicion: str = Field(..., min_length=1, description="Cláusula SI / WHEN")
    accion: str = Field(..., min_length=1, description="Cláusula ENTONCES / THEN")
    excepciones: list[str] = Field(default_factory=list)


class ProcedimientoLogico(BaseModel):
    id: str = Field(..., min_length=1, description="Identificador único, ej: PROC-01")
    nombre: str = Field(..., min_length=1)
    entradas: list[str] = Field(..., min_length=1)
    pasos: list[str] = Field(..., min_length=1)
    salidas: list[str] = Field(..., min_length=1)
    reglas_aplicadas: list[str] = Field(default_factory=list)


class CasoPruebaLogica(BaseModel):
    id: str = Field(..., min_length=1, description="Identificador único, ej: TC-01")
    descripcion: str = Field(..., min_length=1)
    entrada: str = Field(..., min_length=1)
    resultado_esperado: str = Field(..., min_length=1)
    regla_id: str | None = None


class LogicaDominio(BaseModel):
    dominio: str = Field(..., min_length=1)
    entidades: list[EntidadDominio] = Field(..., min_length=1)
    reglas_negocio: list[ReglaNegocio] = Field(..., min_length=1)
    procedimientos: list[ProcedimientoLogico] = Field(..., min_length=1)
    casos_prueba: list[CasoPruebaLogica] = Field(default_factory=list)
    cobertura_reglas_en_pruebas: float = 0.0
    datos_requeridos_dominio: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_integridad_logica(self) -> "LogicaDominio":
        res = validar_logica_dominio(
            entidades=[e.model_dump() for e in self.entidades],
            reglas=[r.model_dump() for r in self.reglas_negocio],
            procedimientos=[p.model_dump() for p in self.procedimientos],
            casos_prueba=[c.model_dump() for c in self.casos_prueba],
        )
        if not res["valido"]:
            raise ValueError(f"LogicaDominio inválida: {'; '.join(res['errores'])}")
        self.cobertura_reglas_en_pruebas = res["cobertura_reglas_en_pruebas"]

        textos = _recolectar_textos(self.model_dump(exclude={"datos_requeridos_dominio"}))
        self.datos_requeridos_dominio = extraer_datos_requeridos("\n".join(textos))
        return self


# --- MODELOS PEDAGÓGICOS (PARA PERSONAS Y TUTORÍA) ---


class ResultadoAprendizaje(BaseModel):
    dimension: Literal["saber", "saber_hacer", "saber_ser"]
    enunciado: str = Field(..., description="Fórmula: Verbo observable + Objeto + Condición/Contexto")

    @model_validator(mode="after")
    def validar_bloom(self) -> "ResultadoAprendizaje":
        res = validar_ra(self.enunciado, self.dimension)
        if not res["valido"]:
            raise ValueError(f"RA '{self.dimension}' inválido: {'; '.join(res['errores'])}")
        return self


class ActividadSecuencia(BaseModel):
    momento: Literal["inicio", "desarrollo", "cierre"]
    subtitulo: str
    minutos: int = Field(..., gt=0)
    estrategia: str
    actividad_facilitador: str
    actividad_estudiante: str
    consigna_literal: str


class CriterioRubrica(BaseModel):
    criterio: str
    dimension: Literal["saber", "saber_hacer", "saber_ser"]
    destacado_4: str
    logrado_3: str
    en_desarrollo_2: str
    inicial_1: str


class ItemCotejo(BaseModel):
    indicador: str
    observaciones: str = ""


class PreguntaTicket(BaseModel):
    dimension: Literal["saber", "saber_hacer", "saber_ser"]
    etiqueta: str
    pregunta: str


class SesionUnidad(BaseModel):
    numero: int = Field(..., ge=1)
    titulo: str
    modulo_o_unidad: str
    publico_objetivo: str = ""
    modalidad: str
    duracion_total_min: int = Field(..., gt=0)
    metodologia_activa: str
    estrategias_resumen: list[str] = Field(..., min_length=1)
    resultados_aprendizaje: list[ResultadoAprendizaje] = Field(..., min_length=3)
    materiales: list[str] = Field(..., min_length=1)
    secuencia: list[ActividadSecuencia] = Field(..., min_length=1)
    nota_facilitador: str = Field(..., min_length=1)
    errores_frecuentes: list[str] = Field(..., min_length=1)
    adaptacion_dua: list[str] = Field(..., min_length=1)
    tipo_instrumento: TipoInstrumento
    criterios_rubrica: list[CriterioRubrica] = Field(default_factory=list)
    items_cotejo: list[ItemCotejo] = Field(default_factory=list)
    indicadores_coevaluacion: list[str] = Field(default_factory=list)
    preguntas_ticket: list[PreguntaTicket] = Field(default_factory=list)
    items_cotejo_o_preguntas: list[str] = Field(default_factory=list)
    reglas_relacionadas: list[str] = Field(default_factory=list)
    cantidad_grupos: int = Field(default=0, ge=0)
    grupos_exponen: int = Field(default=0, ge=0)
    datos_requeridos_pendientes: list[str] = Field(default_factory=list)
    advertencias_auditoria: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_integridad(self) -> "SesionUnidad":
        dims = {ra.dimension for ra in self.resultados_aprendizaje}
        faltantes = {"saber", "saber_hacer", "saber_ser"} - dims
        if faltantes:
            raise ValueError(
                f"Sesión {self.numero}: faltan resultados de aprendizaje para {sorted(faltantes)}."
            )

        acts_dict = [
            {"momento": a.momento, "nombre": a.subtitulo, "minutos": a.minutos, "estrategia": a.estrategia}
            for a in self.secuencia
        ]
        cron = validar_cronograma(
            self.duracion_total_min,
            acts_dict,
            cantidad_grupos=self.cantidad_grupos,
            grupos_exponen=self.grupos_exponen,
        )
        if not cron["valido"]:
            raise ValueError(f"Sesión {self.numero}: {'; '.join(cron['errores'])}")

        niveles_bloom: set[str] = set()
        for ra in self.resultados_aprendizaje:
            niveles_bloom.update(validar_ra(ra.enunciado, ra.dimension)["niveles_compatibles"])

        alin = validar_alineamiento_constructivo(
            niveles_bloom, acts_dict, self.tipo_instrumento, self.metodologia_activa
        )
        if not alin["valido"]:
            raise ValueError(f"Sesión {self.numero}: {'; '.join(alin['errores'])}")

        met_alcance = validar_alcance_metodologia(self.metodologia_activa, total_sesiones=0)
        advertencias = list(self.advertencias_auditoria)
        for adv in cron["advertencias"] + alin["advertencias"]:
            if adv not in advertencias:
                advertencias.append(adv)
        if met_alcance.get("advertencia_externa"):
            adv_ext = met_alcance["advertencia_externa"]
            if adv_ext not in advertencias:
                advertencias.append(adv_ext)
        self.advertencias_auditoria = advertencias

        bloques_texto = _recolectar_textos(
            self.model_dump(exclude={"datos_requeridos_pendientes", "advertencias_auditoria"})
        )
        detectados = extraer_datos_requeridos("\n".join(bloques_texto))
        existentes = list(self.datos_requeridos_pendientes)
        vistos = {x.lower() for x in existentes}
        for d in detectados:
            if d.lower() not in vistos:
                existentes.append(d)
                vistos.add(d.lower())
        self.datos_requeridos_pendientes = existentes
        return self


class ItemMapaCurricular(BaseModel):
    numero: int = Field(..., ge=1)
    titulo: str
    resultado_aprendizaje: str
    metodologia_estrategia: str
    instrumento_evaluacion: TipoInstrumento
    duracion_min: int = Field(..., gt=0)

    @model_validator(mode="after")
    def validar_ra_mapa(self) -> "ItemMapaCurricular":
        res = validar_ra(self.resultado_aprendizaje, "saber_hacer")
        if not res["valido"]:
            raise ValueError(f"Mapa Curricular unidad {self.numero}: {'; '.join(res['errores'])}")
        return self


class ResumenOperativo(BaseModel):
    total_sesiones: int
    carga_horaria_total_min: int
    metodologias_utilizadas: list[str]
    tiene_datos_pendientes: bool
    total_datos_pendientes: int
    cobertura_competencias: list[Literal["saber", "saber_hacer", "saber_ser"]]
    total_entidades: int = 0
    total_reglas_negocio: int = 0
    total_procedimientos: int = 0
    total_casos_prueba: int = 0
    cobertura_reglas_en_pruebas: float = 0.0


class EstadoCortexGen(BaseModel):
    schema_version: str = "2.0.0"
    titulo: str
    formato_pedagogico: FormatoPedagogico
    publico_objetivo: str
    modalidad_y_contexto: str
    competencia_terminal_saber: str
    competencia_terminal_saber_hacer: str
    competencia_terminal_saber_ser: str
    fuente_md: str | None = None
    logica_dominio: LogicaDominio | None = None
    mapa_curricular: list[ItemMapaCurricular] = Field(..., min_length=1)
    aprobada_fase_2: bool = False
    sesiones: list[SesionUnidad] = Field(default_factory=list)


class ManualCortexGen(BaseModel):
    schema_version: str = "2.0.0"
    titulo: str
    formato_pedagogico: FormatoPedagogico
    publico_objetivo: str
    modalidad_y_contexto: str
    competencia_terminal_saber: str
    competencia_terminal_saber_hacer: str
    competencia_terminal_saber_ser: str
    fuente_md: str | None = None
    logica_dominio: LogicaDominio | None = None
    sesiones: list[SesionUnidad] = Field(..., min_length=1)
    resumen_operativo: ResumenOperativo | None = None

    def recolectar_todos_datos_requeridos(self) -> list[str]:
        vistos: set[str] = set()
        salida: list[str] = []
        for s in self.sesiones:
            for d in s.datos_requeridos_pendientes:
                if d.lower() not in vistos:
                    vistos.add(d.lower())
                    salida.append(d)
        if self.logica_dominio:
            for d in self.logica_dominio.datos_requeridos_dominio:
                if d.lower() not in vistos:
                    vistos.add(d.lower())
                    salida.append(d)
        return salida

    def calcular_resumen_operativo(self) -> ResumenOperativo:
        datos = self.recolectar_todos_datos_requeridos()
        ld = self.logica_dominio
        return ResumenOperativo(
            total_sesiones=len(self.sesiones),
            carga_horaria_total_min=sum(s.duracion_total_min for s in self.sesiones),
            metodologias_utilizadas=sorted({s.metodologia_activa for s in self.sesiones}),
            tiene_datos_pendientes=len(datos) > 0,
            total_datos_pendientes=len(datos),
            cobertura_competencias=["saber", "saber_hacer", "saber_ser"],
            total_entidades=len(ld.entidades) if ld else 0,
            total_reglas_negocio=len(ld.reglas_negocio) if ld else 0,
            total_procedimientos=len(ld.procedimientos) if ld else 0,
            total_casos_prueba=len(ld.casos_prueba) if ld else 0,
            cobertura_reglas_en_pruebas=ld.cobertura_reglas_en_pruebas if ld else 0.0,
        )

    @model_validator(mode="after")
    def validar_alcance_y_referencias(self) -> "ManualCortexGen":
        total_sesiones = len(self.sesiones)
        reglas_validas = {r.id for r in self.logica_dominio.reglas_negocio} if self.logica_dominio else set()
        for s in self.sesiones:
            alc = validar_alcance_metodologia(s.metodologia_activa, total_sesiones=total_sesiones)
            if alc["errores"]:
                raise ValueError(f"Sesión {s.numero}: {'; '.join(alc['errores'])}")
            if self.logica_dominio and s.reglas_relacionadas:
                huerfanas = [r for r in s.reglas_relacionadas if r not in reglas_validas]
                if huerfanas:
                    raise ValueError(
                        f"Sesión {s.numero}: referencia reglas inexistentes en LogicaDominio: {huerfanas}"
                    )
        self.resumen_operativo = self.calcular_resumen_operativo()
        return self

    @classmethod
    def to_json_schema_draft_2020_12(cls) -> dict[str, Any]:
        schema = cls.model_json_schema()
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        return schema

    @classmethod
    def desde_estado(cls, estado: EstadoCortexGen) -> "ManualCortexGen":
        if not estado.sesiones:
            raise ValueError("El manual aún no tiene unidades/sesiones guardadas en Fase 3.")
        return cls(
            schema_version=estado.schema_version,
            titulo=estado.titulo,
            formato_pedagogico=estado.formato_pedagogico,
            publico_objetivo=estado.publico_objetivo,
            modalidad_y_contexto=estado.modalidad_y_contexto,
            competencia_terminal_saber=estado.competencia_terminal_saber,
            competencia_terminal_saber_hacer=estado.competencia_terminal_saber_hacer,
            competencia_terminal_saber_ser=estado.competencia_terminal_saber_ser,
            fuente_md=estado.fuente_md,
            logica_dominio=estado.logica_dominio,
            sesiones=sorted(estado.sesiones, key=lambda s: s.numero),
        )
