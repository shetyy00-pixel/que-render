# Guion de "¿Qué exporta Latinoamérica?" — fuente de verdad para md, ElevenLabs y script.json
# (id, texto). Los ids c_ son bolitas (las graba Beli aparte, con acento).
REG = {'CAM': 'MÉXICO Y CENTROAMÉRICA', 'CAR': 'EL CARIBE', 'SUD': 'SUDAMÉRICA'}
LINES = [
 ('h1', '¿Qué exporta Latinoamérica al mundo?'),
 ('h2', 'Sin México, medio planeta se quedaría sin guacamole... y sin Chile, a tu móvil le costaría mucho más tener batería.'),
 ('h3', 'Y te adelanto algo: las famosas nueces de Brasil... casi no vienen de Brasil.'),
 ('h4', 'Hoy vamos país por país: qué vende cada uno, a quién se lo vende... y qué pasaría sin él. ¡Empezamos!'),

 # --- México y Centroamérica
 ('n_MEX', 'México: lo que más dinero le da son... ordenadores. Casi uno de cada tres ordenadores y servidores que se exportan en el mundo sale de México.'),
 ('s_MEX', 'Pero lo que de verdad no le puede faltar al planeta es esto: el aguacate. Cuatro de cada diez aguacates del mundo son mexicanos. Y la cerveza: más de un tercio de toda la cerveza que se exporta es mexicana. Número uno en las dos.'),
 ('a_MEX', '¿Y adónde va todo eso? Casi todo cruza la frontera: Estados Unidos se queda casi nueve de cada diez aguacates y más de nueve de cada diez cervezas. Los aguacates que sobran van a Canadá y Japón.'),
 ('x_MEX', 'Y aún hay más: México es el número uno en tomates, y de sus fábricas sale más de la mitad de las camionetas pickup que se exportan en el mundo.'),
 ('c_MEX', '¿Guacamole sin aguacate mexicano? ¡Ni lo sueñes, güey!'),
 ('n_GTM', 'Guatemala: plátanos, sí... pero su joya es una especia que casi nadie conoce: el cardamomo. Guatemala vende más de la mitad del cardamomo del mundo.'),
 ('a_GTM', '¿Y quién lo compra? Arabia Saudí y Emiratos Árabes. Allí lo echan al café árabe. Los plátanos, en cambio, se van a Estados Unidos y Canadá.'),
 ('r_CAM', 'Ráfaga centroamericana: El Salvador, camisetas, sobre todo para Estados Unidos. Honduras, café, para Estados Unidos y Alemania. Y Nicaragua, oro... y puros: es el segundo del mundo.'),
 ('n_CRI', 'Costa Rica: lo que más exporta no es fruta... es material médico, como catéteres. Pero el dato bestia es otro: casi seis de cada diez piñas que se venden en el mundo son de Costa Rica.'),
 ('a_CRI', 'Van a Estados Unidos... y a media Europa: Bélgica, España, Países Bajos e Italia.'),
 ('n_PAN', 'Panamá: plátanos, sobre todo para Países Bajos. Pero lo que de verdad vende Panamá no va dentro de un barco... porque los barcos pasan por él.'),
 ('spPa', 'Por el Canal de Panamá pasa entre el tres y el cinco por ciento de todo el comercio marítimo del mundo, con barcos de ciento setenta países.'),
 ('spPb', 'Sin el canal, un barco que va de Asia a Nueva York tendría que bajar hasta el sur de Chile... y dar la vuelta a todo el continente.'),

 # --- El Caribe
 ('n_CUB', 'Cuba: puros. Los famosos habanos son lo que más exporta. Y casi no van a Estados Unidos, por el embargo: se los llevan Macao, Hong Kong, Alemania, Chipre y Suiza. Y su ron tiene un cliente favorito: España.'),
 ('n_DOM', 'República Dominicana: lo que más exporta es material médico y oro. Pero ojo, porque el país que más puros vende del mundo no es Cuba... es este. Tres de cada diez puros del planeta son dominicanos.'),
 ('a_DOM', 'Y casi todos acaban en Estados Unidos. El oro, en cambio, se va a Suiza y a la India.'),
 ('n_HTI', 'Haití: camisetas. La ropa es casi todo lo que vende, y ocho de cada diez camisetas van a Estados Unidos.'),

 # --- Sudamérica
 ('n_COL', 'Colombia: lo que más vende es petróleo, para Estados Unidos y Panamá. Pero lo que más se nota en el mundo es el café... y las flores.'),
 ('s_COL', 'Más de la mitad de los claveles del planeta son colombianos. Y es el tercero del mundo en café, después de Brasil y Vietnam.'),
 ('a_COL', 'Las flores vuelan sobre todo a Estados Unidos: cuando allí regalan flores por San Valentín, muchas salen de aquí. Y su carbón, en cambio, viaja hasta Corea del Sur y Turquía.'),
 ('n_VEN', 'Venezuela: petróleo, y casi nada más. Tiene las mayores reservas de petróleo del planeta, y lo vende a Estados Unidos, India, España y China.'),
 ('n_ECU', 'Ecuador: primero, petróleo. Pero mira esto: es el número uno del mundo en plátanos... y en gambas y langostinos. Uno de cada tres langostinos que se exportan en el mundo es ecuatoriano.'),
 ('a_ECU', 'Y China se lleva la mitad. Los plátanos, en cambio, van a Rusia, Estados Unidos y Alemania. Además, es el segundo del mundo en cacao, el del chocolate. Y segundo en rosas: Estados Unidos... y, curiosamente, Kazajistán.'),
 ('n_PER', 'Perú: cobre. Es el segundo del mundo, y tres cuartas partes van a China.'),
 ('s_PER', 'Pero también es el número uno en arándanos: uno de cada tres del planeta. Número uno en uvas. Y segundo en aguacates, por detrás de México. Ah, y es el número uno en plata.'),
 ('a_PER', 'Los arándanos y las uvas van sobre todo a Estados Unidos y a Países Bajos, la puerta de entrada a Europa.'),
 ('n_BRA', 'Brasil: el gigante. Lo que más dinero le da es el petróleo... pero lo increíble es la comida.'),
 ('s_BRA', 'Más de la mitad de la soja del mundo. Siete de cada diez kilos de azúcar de caña. Uno de cada tres sacos de café. Y es el número uno en carne de vaca y en pollo.'),
 ('a_BRA', 'Y casi toda la soja va a un solo país: China. Tres de cada cuatro barcos. Su hierro, el segundo del mundo después de Australia, también va sobre todo a China.'),
 ('c_BRA', '¡Oi! Sin nosotros, el mundo se queda sin café... ¡y sin azúcar!'),
 ('n_BOL', 'Bolivia: gas natural, por tubería, para Brasil y Argentina. Pero tiene un secreto...'),
 ('spBa', '¿Las nueces de Brasil? La mitad de las que se venden en el mundo... son de Bolivia. Brasil solo vende una de cada diez.'),
 ('spBb', 'Y Bolivia también es la segunda del mundo en plata, después de Perú. Más de la mitad va a China. Fíjate: Perú, Bolivia y Argentina juntos venden casi siete de cada diez kilos de mineral de plata del mundo.'),
 ('n_PRY', 'Paraguay: soja, sobre todo para Argentina. Y algo rarísimo para un país sin mar: vende electricidad.'),
 ('s_PRY', 'La presa de Itaipú, que comparte con Brasil, produce tanta energía que Paraguay le vende lo que le sobra a Brasil y a Argentina.'),
 ('n_URY', 'Uruguay: celulosa, la pasta con la que se hace el papel. Es el segundo del mundo, después de Brasil, y va a China, Italia y Alemania. Y carne de vaca, para Estados Unidos y China. No es raro: en Uruguay hay más vacas que personas.'),
 ('n_ARG', 'Argentina: harina de soja, la que se usa para dar de comer a cerdos y pollos de medio mundo. Es la número uno, empatada con Brasil.'),
 ('s_ARG', 'Y es la primera en aceite de soja: casi la mitad del mundo, y más de la mitad se va a la India. Ah, y también es la número uno en cacahuetes.'),
 ('c_ARG', '¡Che, y la mejor carne del mundo también es nuestra, eh!'),
 ('n_CHL', 'Y terminamos en Chile: cobre. Es el número uno del mundo: casi tres de cada diez toneladas de concentrado de cobre salen de aquí, y China se lleva dos tercios.'),
 ('spLa', 'Pero lo más importante para el futuro es esto: el litio. Chile vende siete de cada diez kilos de carbonato de litio del mundo. Y Argentina, casi otros dos.'),
 ('spLb', 'Ese litio va a China y a Corea del Sur... y acaba en las baterías de los coches eléctricos y de tu móvil.'),
 ('spLc', 'Y Chile tiene más récords: número uno en cerezas, que en China se regalan en Año Nuevo... y número uno en yodo.'),

 # --- Ranking y final
 ('rk', 'Y este es el top diez de récords: productos en los que un solo país latinoamericano vende más de la mitad de todo lo que se exporta en el mundo. Chile sale tres veces.'),
 ('e1', 'Y este es el resultado final.'),
 ('e2', 'Seis países viven sobre todo del campo y del mar. Seis, de sus fábricas. Cinco, del petróleo y el gas. Y tres, de sus minas.'),
 ('e3', '¿Y tu país? ¿Qué es lo que más exporta? Te leo en los comentarios.'),
]
