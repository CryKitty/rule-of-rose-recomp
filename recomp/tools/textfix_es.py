#!/usr/bin/env python3
"""textfix_es.py ISO [OUT] -- write recomp/rt/textfix_es.h, the Spanish text fix.

The European disc (SLES-54218) leaves some of its Spanish texts in English,
German or Italian: scripted lines, descriptions, the question of the rubbish
bins where items are kept, two gossip scenes. This finds those texts in the
Spanish script files of a disc image and writes our Spanish replacements as a
C table, which rt/textfix.c lays over the disc reads (--fix-text on).

Texts are found by the SHA-1 of the original string (first 16 hex digits), so
no game text is kept here. A replacement fits the room of the original (the
string, its terminator and the padding to 4 bytes), so nothing in the files
moves. Talk tables (offset/length entries and their strings) are rewritten
whole inside the same bytes.
"""
import hashlib, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from rorcore.iso9660 import IsoImage

# SHA-1 prefix of the original string -> replacement   # worlds where it occurs
FIX = {
    "86d8714e576107b2": '#F020#R...Siguiendo al chico#npor el camino,#w120#f005#w005#r#F020llegó a una enorme#ny vieja mansión.#w120#f010#a010#w010##',  # W001
    "d2dc87f8a1e2bdba": '#F020#RUnos niños con bolsas en#nla cabeza están golpeando#nalgo con un palo...#i0003#f005#w005#r#F020La chica desafortunada sintió#nmiedo y se dirigió#na la puerta...#i0003#f010#a010#w010##',  # W001
    "2468cdba8bb470da": '#RHay un gran retrato#nen la pared.#K003##',  # W001 W005 W006 W013
    "eaa0e02bf49baae8": '#RUn retrato tiznado#nen la pared.#K003##',  # W001 W005 W006 W013
    "e6f324c2fb965210": '#RSe ve el jardín, solitario#nbajo el sol poniente.#nEstá desierto...#K003##',  # W001 W005 W013
    "381a4d289888e174": '#R#n¿Guardar objeto?',  # W001 W002 W003 W004 W005 W006 W007 W008 W010 W011 W012 W013
    "900680dad07e357f": '#RLa lámpara está apagada.#K003##',  # W001
    "daa205bab84efb58": '#F020#RSoy el Caballero Cubo,#nguardián de promesas.#i0003#f005#w005#r#F020... Pero el tiempo#npuede ser cruel.#nPorque yo me he hecho mayor#ny no recuerdo el pasado. #i0003#f005#w005#r#F020Tú sabes a qué me refiero#ny sé que tú lo sabes. #i0003#f005#w005#r#F020... Sin embargo,#ntú ahora no#nlo sabes ni lo#npuedes recordar.#i0003#f005#w005#r#F020Vamos a recordar juntos#npara poder acordarnos#nde nuestra promesa.#i0003#f010#a010#w010##',  # W002
    "94f0a4a24c72b5a7": '#F020#R... Si la memoria no#nme falla,#i0003#f005#w005#r#F020la mariposa que tienes#nen las manos es de un#nazul precioso...#i0003#f005#w005#r#F020Pero qué molesto es lo#nque te impide avanzar.#i0003#f005#w005#r#F020Si fuera más joven, te#nayudaría... Ofrece la#nmariposa, pase lo que pase.#nÉsa es tu única pista.#i0003#f010#a010#w010##',  # W002
    "1ef7d6942f520a4e": "#F020#RPara usar el#ncomando 'oler'#nabre la pantalla#ndel menú y#nselecciona un#nobjeto adecuado.#i0003#f005#w005#r#F020Luego cierra la#npantalla del menú#ny pulsa el botón ¶.#n*En este tutorial,#nla Caja de snacks#nno se puede soltar.#i0003#f010#a010#w010##",  # W002
    "0610f860deb96bb5": '#F020#RPero el perro se quedó#nquieto, sin moverse. #i0003#f005#w005#r#F020Miraba a la chica como#nsi esperara a ver#nqué hacía.#i0003#f010#a010#w010##',  # W002
    "f5d4a57f93ad79ec": '#R¡Chu, chu!',  # W002
    "77979095239318d8": '#RQué sucia...#w040##',  # W002
    "aedfda4b1506e1b5": '#R¿Has vuelto a armar lío?',  # W003
    "f547289e541b5250": '#REsto es imperdonable...',  # W003
    "d8f6909b5e7d2434": '#R¿Me prestáis atención?',  # W003
    "3c45cc3bfd6980af": '#RAsí concluye el mensaje#nde la Princesa.',  # W003
    "78bf63b66f835901": '#R#X60  12 de abril de 1930#X60#n#X60Hoy le he echado a esa niña#n#X60una buena bronca.#n#X60Cuando descubrí#n#X60que había dejado#K003#r#X60escapar al conejo,#n#X60fue la gota que colmó#n#X60el vaso. En cuanto#n#X60saqué el puntero#n#X60para castigarla,#n#X60empezó a protestar#n#X60otra vez...#K003#r#X60...Pero aún es muy#n#X60joven. Se rindió y#n#X60pidió perdón, así que#n#X60lo dejé pasar.#n#X60En el fondo soy una#n#X60maestra muy comprensiva.#K003##',  # W003
    "e92c98c16cc1a2e0": '#RO sea, se pasa el día#ncomiendo snacks.#nEs un pesado.#K003##',  # W004
    "b03b42ddfe91db3c": '#F020#REl príncipe glotón dijo:#i0003#f010#a010#w010##',  # W004
    "ad53f1ea4e32a5a4": '#RHay un osito de peluche#nviejo sin cola.#K003##',  # W004
    "8fd03108d3087eab": "#R'Te ha llamado el#nSr. Hoffman, ¿verdad?#K003#rMás te vale no hacerle#nesperar, o... Je, je, je.'#K003##",  # W005
    "c6cd40cc1a21a262": '#R... Jennifer recogió un trozo#nde papel arrugado que#nalguien le había tirado.#K003#r... En él ponía:#K003##',  # W005
    "61adc7d9828ed2d9": '#RLA LEYENDA DEL PERRO#nES MENTIRA DE WENDY#K003##',  # W005 W006 W013
    "7d72e4534b72c1a6": '#RLa pizarra está llena#nde palabras meticulosamente#nescritas.#K003##',  # W005 W006 W013
    "6828ab2395f67dfb": '#RLa pared está llena de#ndibujos que parecen#nhechos por un niño.#K003##',  # W005 W006 W013
    "bc2c9fe62600f5ae": '#REs una foto de grupo#ndescolorida sacada delante#nde la mansión.#K003##',  # W005
    "01bdab292cc9e704": '#R... Jennifer recogió un#npapel arrugado que#nle habían tirado.#K003#r... En él ponía:#K003##',  # W005
    "7f50e5542d919f34": "#R'¡VEN AL SALÓN!'#K003##",  # W005
    "26782b71534c7d97": '#RUna bicicleta de adulto#ncubierta de polvo.#K003##',  # W005 W006 W013
    "edf4c2ec9441b970": '#RHay una bicicleta de#nadulto. Está cubierta#nde polvo.#K003##',  # W005 W006 W013
    "449a99d063402a73": '#RLas herramientas del jardín#nestán bien colocadas. #K003#rParecen bien conservadas.#K003##',  # W005 W006 W013
    "594707fc78e39285": '#R#F090El perro y la princesa mentirosa#w410#f090#w490##',  # W006
    "9b5b69f74b89c0f4": '#ROBSEQUIO DE ESTE MES:#nMARIPOSA PRECIOSA,#nUNA POR PERSONA#K003##',  # W006
    "cc372832c36d34d5": '#RMi querido amigo...#nNo quiero volver a#nperderte.#nTe protegeré...#nsiempre, hasta que#nmuera...#F020#w090#f010#a010#w010##',  # W007
    "e3638a7cf5382759": '#RCon un disco, la sala#nse llenaría de música.#K003##',  # W007
    "6f592e1de74d1c3f": '#F020#R... Si la memoria no#nme falla,#i0003#f005#w005#r#F020has venido aquí por un#ntruco que te ha jugado#ntu memoria.#i0003#f005#w005#r#F020¿O es el error de una#nprincesa triste que no#npuede aceptar la tragedia?#i0003#f005#w005#r#F020El encuentro del príncipe#ny la princesa... Ésa fue#nla causa de todo.#i0003#f005#w005#r#F020Escucha y acepta los#nsentimientos de la#nprincesa... Ésa es#ntu única pista.#i0003#f010#a010#w010##',  # W008
    "11e9ed6ad35b2909": '#F020#R... Si la memoria no#nme falla,#i0003#f005#w005#r#F020has alcanzado tu libertad#ny mejorado tu vínculo#ncon la princesa...#i0003#f005#w005#r#F020Sin embargo, los sentimientos#ndel hombre que traicionaste#naún persisten.#i0003#f005#w005#r#F020Robándole su instrumento#nde justicia, le has negado#nincluso la muerte.#i0003#f005#w005#r#F020¿Traicionarás incluso#na la princesa? Todo depende#nde lo que hagas ahora...#i0003#f005#w005#r#F020Recuerda tu juramento a#nla princesa... Ésa es#ntu única pista.#i0003#f010#a010#w010##',  # W008
    "dc93435027ba3b9f": '#RBuenas noches.#w070##',  # W008
    "46f44577281ab7ba": '#RAquí hay todo tipo de basura.#K003##',  # W008
    "fdcf505362903e96": '#RHay restos de comida por#nla mesa maloliente.#K003##',  # W008
    "96637099798b3452": '#RNo encontraron al amigo de la chica...#K003##',  # W013
    "a00a1d8003d31605": '#RLA RATA TE#nCORTA EL PASO#K003##',  # W013
    "bec264881692fcbc": "#F020#REsta vez tampoco era el mejor#namigo de la chica.#i0003#f005#w005#r#F020'Le ha pasado algo#nterrible...'#i0003#f005#w005#r#F020Por las imágenes aterradoras#nde su cabeza, la pobre chica#nestaba destrozada.#i0003#f010#a010#w010##",  # W013
    "71892fcf4ee41c94": '#RLA CABRA TE#nCORTA EL PASO#K003##',  # W013
    "ae6b7da1261f5866": '#REL CERDO TE#nCORTA EL PASO#K003##',  # W013
    "1ed11d9db6cc6974": 'Sí         #0#0No#0#0',  # W001 W002 W003 W004 W005 W006 W008 W010 W011 W012 W013
    "1624ff89c2651bcf": 'Sí        #0#0No#0#0##',  # W002
    "54f55f16e7d64483": 'Sí         #0#0No#0#0',  # W002
    "29e72ecb3edb7d43": 'Sí         #0#0No#0#0',  # W002
    "4e212cf8071a43c9": 'Sí    #0#0No#0#0',  # W007
    "75c8e9dae9d60a0a": '#RRango social#nClase alta#K003##',  # W002 W003 W004 W010 W011 W012
    "a31fad4f6aa14432": '#F020#RLa chica desafortunada se dio#ncuenta de que aquella era#nla vieja mansión...#i0003#f005#w005#r#F020Por desgracia, pese al#nhermoso atardecer, aquel#nfue un día aciago.#i0003#f005#w005#r#F020Sólo el silencioso#ncompañero de la chica#nveía cómo pasaba miedo.#i0003#f005#w005#r#F020... Y así comenzó aquel día.#i0003#f010#a010#w010##',  # W005
    "53432f1b19dd6509": '#RNo podía abandonar#na Brown...#F020#K003#f010#a010#w010##',  # W007
    "c746198485395d39": '#RNo podía abandonar#na Brown...#F020#K003#f010#a010#w010##',  # W007
    "edbcfad76d0f28f6": '#R#X80 16 de noviembre#n#X80#n#X80Querida Wendy, mi visitante#n#X80de la ventana:#n#X80#n#X80El hombre me llama Joshua,#n#X80pero me llamo Jennifer.#n#X80He estado en esta habitación #K003#r#X80desde que me salvó.#n#X80Es un buen tipo...#n#X80pero no me dejará ir.#K003##',  # W007
    "8d8f924dad95810f": '#RAl Sr. Hoffman le encantaba#nemitir por la#nmegafonía...#F020#K003#f010#a010#w010##',  # W007
    "e40e3dc715cf3818": '#R...Se pueden meter#ncosas dentro.#K003##',  # W012
    "29fd6c2b4b312b57": "#RMientras a la princesa se#nle llenaban los ojos de lágrimas#nante una ecuación en la pizarra, dijo:#K003#r'El Sr. Hoffman da mucho#nmiedo cuando se enfada...'#K003#r*sollozo* *sollozo*#K003##",  # W003
    "f772ce16fc566452": '#F020#RCómo guardar#n#nPuedes guardar tu progreso#nhablando con los Caballeros#nCubo que hay por el juego.#i0003#f010#a010#w010##',  # W001
    "48579b39cc4256ab": '#R¿Sí?##',  # W002
    "5216e1a2f3641808": '#R¿No?##',  # W002
    "51411b95bee1ff4e": "#F020#RAcerca de los mapas#n#L#X110Puedes ver un mapa#n#L#X110seleccionándolo#n#L#X110y eligiendo#n#L#X110la opción ''Usar'' o bien#n#L#X110pulsando el botón SELECT.#i0003#f005#w005#r#F020#L#X110Puedes acercar o alejar#n#L#X110el mapa pulsando el#n#L#X110botón ¬, o desplazarte por él#n#L#X110con el joystick#n#L#X110analógico izquierdo.#i0003#f010#a010#w010##",  # W002
}

# SHA-1 prefix of a talk table with its strings -> the new strings, in order
TALK = {
    "3e00ee4da1106983": [  # W002, EVT02: witch gossip
        'Oye, oye... ¿Te has enterado?',
        'A las brujas les gusta limpiar.#nSiempre llevan escoba, ¿no?#n',
        'Pero esa bruja de ahí#nsólo tiene trapos.#n',
        'Oye, oye... ¿Te has enterado?',
        'La bruja guarda una llave#nmuy, muy importante.',
        'Te lo digo yo... Ahora sí#nque estamos en un lío.',
        '¡Van a limpiar a la bruja!#n¡La van a dejar bien limpita!',
    ],
    "62ea8fdf3896b608": [  # W010, EVT10: the girls' gossip
        '¡Por aquí!',
        '¡Shhh! ¡Silencio!',
        '¿Sabes qué?#n¿Sabes qué?',
        '¿Qué?',
        'No me gusta. Nunca me llevaré#nbien con ella. ¡Nunca!',
        '¡Es una pesada!',
        '¡Terrible!',
        '¡No soporto verla!',
        '¡Ja, ja, ja, ja!',
        'Se lo ha buscado.',
        'Se lo ha buscado.',
        '¿Somos demasiado crueles?',
        '¡Claro que no!',
        'Tienes razón.#n¡Es culpa suya!#n',
        '¡Shhh! ¡Shhh!',
    ],
}

FILES = re.compile(r"DATA/(SEQ_SPA/W\d+/(AREA\.RPK|W000\.WRD)|EVT_SPA/EVT\d+\.RPK)$", re.I)


def sha(b):
    return hashlib.sha1(b).hexdigest()[:16]


def fnv(b):
    h = 0x811C9DC5
    for x in b:
        h = ((h ^ x) * 0x01000193) & 0xFFFFFFFF
    return h


def talk_tables(data):
    """(offset, size, original, new) for the talk tables to rewrite"""
    for m in re.finditer(rb"(?:strings\x00.{8})+", data, re.S):
        p = m.start()
        ents = [struct.unpack_from("<II", data, q + 8) for q in range(p, m.end(), 16)]
        if not all(p + o + n <= len(data) and data[p + o + n - 1] == 0 for o, n in ents):
            continue
        end = max(p + o + n for o, n in ents)
        new = TALK.get(sha(data[p:end]))
        if new is None:
            continue
        assert len(new) == len(ents)
        first = min(o for o, _ in ents)
        table, strs = b"", b""
        for s in new:
            s = s.encode() + b"\0"
            table += b"strings\0" + struct.pack("<II", first + len(strs), len(s))
            strs += s
        blob = table + bytes(first - len(table)) + strs
        if len(blob) > end - p:
            raise SystemExit("talk table at 0x%x: %d bytes too long" % (p, len(blob) - (end - p)))
        yield p, end - p, data[p:end], blob, sha(data[p:end])


def strings(data):
    """(offset, size, original, new) for the strings to replace"""
    o = 0
    while True:
        e = data.find(b"\0", o)
        if e < 0:
            return
        new = FIX.get(sha(data[o:e])) if e > o and (o == 0 or data[o - 1] == 0) else None
        if new is not None:
            size = e + 1 - o
            while (o + size) % 4 and o + size < len(data) and data[o + size] == 0:
                size += 1
            b = new.encode()
            if len(b) >= size:
                raise SystemExit("0x%x: %r is %d bytes too long" % (o, new, len(b) + 1 - size))
            yield o, size, data[o:o + size], b, sha(data[o:e])
        o = e + 1


def cstr(b):
    out = ""
    for c in b.decode("utf-8", "surrogateescape"):
        x = ord(c)
        if x < 32 or x == 127 or 0xDC80 <= x <= 0xDCFF:
            out += "\\%03o" % (x & 0xFF)
        elif c in "\\\"":
            out += "\\" + c
        else:
            out += c
    return '"' + out + '"'


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "rt", "textfix_es.h")
    rows, found = [], set()
    with IsoImage(sys.argv[1]) as iso:
        paths = sorted(p for p, e in iso.walk(max_depth=3) if not e.is_dir and FILES.search(p.split(";")[0]))
        for path in paths:
            data = iso.read(path)
            for o, size, old, new, key in list(talk_tables(data)) + list(strings(data)):
                found.add(key)
                disc = "\\\\" + path.split(";")[0].replace("/", "\\\\") + ";1"
                rows.append('    { "%s", 0x%x, %d, 0x%08xu, %s, %d },\n' % (disc, o, size, fnv(old), cstr(new), len(new)))
    missing = (set(FIX) | set(TALK)) - found
    if missing:
        raise SystemExit("not on this disc: " + " ".join(sorted(missing)))
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("/* textfix_es.h -- written by recomp/tools/textfix_es.py, do not edit.\n"
                " * { disc file, offset, size, FNV-1a of the original bytes, replacement, its length } */\n")
        f.writelines(rows)
    print("%s: %d replacements" % (out, len(rows)))


if __name__ == "__main__":
    main()
