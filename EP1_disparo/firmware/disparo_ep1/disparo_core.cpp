/*
 * disparo_core.cpp - Logica portable del sistema de disparo EP1. Ver disparo_core.h.
 * Solo aritmetica entera: se ejecuta dentro de la interrupcion de captura del Timer1.
 */
#include "disparo_core.h"

void dc_iniciar(dc_estado_t *s)
{
    s->frac_q16 = 0xFFFF;             /* sin disparo hasta que el lazo principal fije alfa */
    s->invertir = 0;
    s->t_ultimo = s->t_subida = 0;
    s->hay_ultimo = s->hay_subida = 0;
    s->ultimo_fue_subida = 0;
    s->periodo = 33333u;
    s->buenos = 0;
    s->enganchado = 0;
    s->rechazados = 0;
    s->fuera_rango = 0;
}

void dc_perder_sincronismo(dc_estado_t *s)
{
    s->buenos = 0;
    s->enganchado = 0;
    s->hay_ultimo = 0;
    s->hay_subida = 0;
}

dc_orden_t dc_flanco(dc_estado_t *s, uint8_t subida, uint16_t t)
{
    dc_orden_t o = {DC_PAR_NINGUNO, 0};

    /* 1) Rechazo de ruido: un flanco real llega ~8,3 ms despues del anterior y con el tipo
     *    contrario. Lo que llega antes de 3 ms, o repite el tipo, se descarta. */
    if (s->hay_ultimo) {
        uint16_t dt = (uint16_t)(t - s->t_ultimo);          /* resta modular de 16 bits */
        if (dt < DC_BLANK || subida == s->ultimo_fue_subida) {
            s->rechazados++;
            return o;
        }
    }
    s->t_ultimo = t;
    s->hay_ultimo = 1;
    s->ultimo_fue_subida = subida;

    /* 2) Medicion del periodo con flancos de subida consecutivos */
    if (subida) {
        if (s->hay_subida) {
            uint16_t p = (uint16_t)(t - s->t_subida);
            if (p >= DC_PER_MIN && p <= DC_PER_MAX) {
                /* filtro de primer orden: periodo += (p - periodo) / 4 */
                s->periodo = (uint16_t)((int32_t)s->periodo + (((int32_t)p - (int32_t)s->periodo) >> 2));
                if (s->buenos < 255) s->buenos++;
                if (s->buenos >= DC_CICLOS_ENGANCHE) s->enganchado = 1;
            } else {
                s->fuera_rango++;
                s->buenos = 0;
                s->enganchado = 0;
            }
        }
        s->t_subida = t;
        s->hay_subida = 1;
    }

    /* 3) Orden de disparo: solo con sincronismo enganchado y alfa valido */
    if (s->enganchado && s->frac_q16 != 0xFFFF) {
        uint16_t medio = (uint16_t)(s->periodo >> 1);
        uint16_t retardo = (uint16_t)(((uint32_t)medio * s->frac_q16) >> 16);
        o.t_disparo = (uint16_t)(t + retardo);
        o.par = ((subida ? 1u : 0u) ^ (s->invertir ? 1u : 0u)) ? DC_PAR_A : DC_PAR_B;
    }
    return o;
}

int32_t dc_pot_a_alfa(uint16_t adc)
{
    /* Potenciometro al minimo = alfa maximo (casi sin tension); girar en sentido horario sube la tension */
    if (adc > 1023) adc = 1023;
    return DC_ALFA_MAX_CD - ((int32_t)adc * (DC_ALFA_MAX_CD - DC_ALFA_MIN_CD)) / 1023;
}

int32_t dc_pot_a_delta(uint16_t adc)
{
    /* Trimmer de calibracion: centro = 0 grados, zona muerta de +-16 cuentas */
    int32_t c = (int32_t)adc - 512;
    if (c > -16 && c < 16) return 0;
    if (c > 0) c -= 16; else c += 16;
    int32_t d = (c * DC_DELTA_MAX_CD) / 495;
    if (d > DC_DELTA_MAX_CD) d = DC_DELTA_MAX_CD;
    if (d < -DC_DELTA_MAX_CD) d = -DC_DELTA_MAX_CD;
    return d;
}

uint16_t dc_frac_q16(int32_t alfa_cd, int32_t delta_cd, uint16_t ancho_ticks, uint16_t periodo)
{
    /* angulo efectivo = alfa + delta, limitado para que el pulso termine antes del cruce siguiente */
    int32_t a = alfa_cd + delta_cd;
    int32_t ancho_cd = (int32_t)(((uint32_t)ancho_ticks * 36000u) / periodo);   /* ancho del pulso en centesimas */
    int32_t tope = DC_ALFA_TOPE_CD - ancho_cd;
    if (a < DC_ALFA_MIN_CD) a = DC_ALFA_MIN_CD;
    if (a > tope) a = tope;
    return (uint16_t)(((uint32_t)a * 65536u) / 18000u);
}

int32_t dc_rampa(int32_t actual_cd, int32_t objetivo_cd, int32_t paso_max_cd)
{
    /* Arranque suave: bajar alfa (subir la tension) poco a poco; subir alfa es inmediato */
    if (objetivo_cd >= actual_cd) return objetivo_cd;
    if (actual_cd - objetivo_cd > paso_max_cd) return actual_cd - paso_max_cd;
    return objetivo_cd;
}

uint16_t dc_frecuencia_x100(uint16_t periodo)
{
    if (periodo == 0) return 0;
    return (uint16_t)(200000000UL / periodo);      /* 2 MHz * 100 / periodo */
}
