/*
 * disparo_core.h - Logica portable del sistema de disparo EP1 (sin registros del AVR).
 *
 * Recibe los flancos del detector de cruce por cero (marca de tiempo del Timer1 en ticks de
 * 0,5 us) y decide que par de tiristores disparar y en que instante. No toca hardware: por eso
 * se prueba en la PC con test/test_core.cpp antes de cargarlo en el Arduino.
 *
 * Convencion (igual que el Proteus del equipo):
 *   flanco de subida del comparador  = inicio del semiciclo positivo  -> par A (P1 + P4)
 *   flanco de bajada                 = inicio del semiciclo negativo  -> par B (P2 + P3)
 *   el puente JP_POL invierte la asignacion si el transformador quedo con la polaridad contraria.
 *
 * ADVERTENCIA: este sistema controla un rectificador conectado a la red. Es un prototipo
 * educativo, no un equipo certificado. Ver el manual de operacion.
 */
#ifndef DISPARO_CORE_H
#define DISPARO_CORE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define DC_TICK_US_X10      5u          /* 1 tick = 0,5 us (16 MHz / 8) */
#define DC_PAR_NINGUNO      0u
#define DC_PAR_A            1u          /* P1 + P4: semiciclo positivo */
#define DC_PAR_B            2u          /* P2 + P3: semiciclo negativo */

/* Limites de frecuencia de red aceptados: 54 a 66 Hz (60 Hz +-10 %) */
#define DC_PER_MIN          30303u      /* ticks = 1/66 Hz */
#define DC_PER_MAX          37037u      /* ticks = 1/54 Hz */
#define DC_BLANK            6000u       /* 3 ms: flancos mas cercanos al anterior son ruido */
#define DC_CICLOS_ENGANCHE  10u         /* periodos validos seguidos para enganchar */

/* Angulos en centesimas de grado (entero, sin punto flotante en las interrupciones) */
#define DC_ALFA_MIN_CD      500         /*   5,00 grados */
#define DC_ALFA_MAX_CD      17000       /* 170,00 grados */
#define DC_ALFA_TOPE_CD     17500       /* alfa + delta nunca pasa de 175 grados */
#define DC_DELTA_MAX_CD     3000        /* calibracion de fase +-30 grados */

typedef struct {
    /* entrada del lazo principal */
    uint16_t frac_q16;      /* fraccion del semiciclo en la que se dispara (alfa/180 en Q16) */
    uint8_t  invertir;      /* 1 = JP_POL colocado */
    /* estado del sincronismo */
    uint16_t t_ultimo;      /* ultimo flanco aceptado (cualquiera) */
    uint16_t t_subida;      /* ultimo flanco de subida aceptado */
    uint8_t  hay_ultimo, hay_subida;
    uint8_t  ultimo_fue_subida;
    uint16_t periodo;       /* periodo filtrado en ticks */
    uint8_t  buenos;        /* periodos validos consecutivos */
    uint8_t  enganchado;
    uint16_t rechazados;    /* flancos descartados por ruido (diagnostico) */
    uint16_t fuera_rango;   /* periodos fuera de 54-66 Hz (diagnostico) */
} dc_estado_t;

typedef struct {
    uint8_t  par;           /* DC_PAR_NINGUNO, DC_PAR_A o DC_PAR_B */
    uint16_t t_disparo;     /* instante del disparo en ticks del Timer1 */
} dc_orden_t;

void       dc_iniciar(dc_estado_t *s);
/* Llamar en la interrupcion de captura. subida = 1 si el flanco es de subida. */
dc_orden_t dc_flanco(dc_estado_t *s, uint8_t subida, uint16_t t);
/* Perdida de sincronismo (sin flancos durante mas de 30 ms): lo llama el lazo principal. */
void       dc_perder_sincronismo(dc_estado_t *s);

/* Utilidades del lazo principal */
int32_t    dc_pot_a_alfa(uint16_t adc);                 /* 0..1023 -> alfa en centesimas (horario = mas tension) */
int32_t    dc_pot_a_delta(uint16_t adc);                /* 0..1023 -> -30..+30 grados, zona muerta central */
uint16_t   dc_frac_q16(int32_t alfa_cd, int32_t delta_cd, uint16_t ancho_ticks, uint16_t periodo);
int32_t    dc_rampa(int32_t actual_cd, int32_t objetivo_cd, int32_t paso_max_cd);
uint16_t   dc_frecuencia_x100(uint16_t periodo);        /* Hz x 100 */

#ifdef __cplusplus
}
#endif
#endif
