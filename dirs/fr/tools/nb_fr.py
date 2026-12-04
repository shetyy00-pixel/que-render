"""Vecinos con frontera terrestre (países de la lista de 197; se cuentan territorios de ultramar:
Francia-Brasil/Surinam por la Guayana, Francia-Países Bajos por San Martín, Reino Unido-España por Gibraltar,
Reino Unido-Chipre por Acrotiri y Dhekelia, Dinamarca-Canadá por la isla Hans, España-Marruecos por Ceuta y Melilla).
El Sáhara Occidental no está en la lista, así que no cuenta como vecino."""
NB = {
 # Norteamérica y Centroamérica
 'MEX': 'USA GTM BLZ', 'USA': 'CAN MEX', 'CAN': 'USA DNK', 'GTM': 'MEX BLZ SLV HND', 'BLZ': 'MEX GTM', 'SLV': 'GTM HND',
 'HND': 'GTM SLV NIC', 'NIC': 'HND CRI', 'CRI': 'NIC PAN', 'PAN': 'CRI COL',
 # Caribe
 'CUB': '', 'JAM': '', 'HTI': 'DOM', 'DOM': 'HTI', 'BHS': '', 'KNA': '', 'ATG': '', 'DMA': '', 'LCA': '', 'VCT': '', 'BRB': '', 'GRD': '', 'TTO': '',
 # Sudamérica
 'COL': 'PAN VEN BRA PER ECU', 'VEN': 'COL BRA GUY', 'GUY': 'VEN BRA SUR', 'SUR': 'GUY BRA FRA', 'ECU': 'COL PER',
 'PER': 'ECU COL BRA BOL CHL', 'BRA': 'FRA SUR GUY VEN COL PER BOL PRY ARG URY', 'BOL': 'BRA PRY ARG CHL PER',
 'PRY': 'BOL BRA ARG', 'URY': 'BRA ARG', 'ARG': 'CHL BOL PRY BRA URY', 'CHL': 'PER BOL ARG',
 # Europa
 'ESP': 'PRT FRA AND GBR MAR', 'PRT': 'ESP', 'AND': 'ESP FRA', 'FRA': 'ESP AND MCO ITA CHE DEU LUX BEL BRA SUR NLD', 'MCO': 'FRA',
 'GBR': 'IRL ESP CYP', 'IRL': 'GBR', 'ISL': '', 'NOR': 'SWE FIN RUS', 'SWE': 'NOR FIN', 'FIN': 'SWE NOR RUS', 'DNK': 'DEU CAN',
 'NLD': 'BEL DEU FRA', 'BEL': 'FRA LUX DEU NLD', 'LUX': 'BEL FRA DEU', 'DEU': 'DNK POL CZE AUT CHE FRA LUX BEL NLD',
 'CHE': 'FRA DEU AUT LIE ITA', 'LIE': 'CHE AUT', 'AUT': 'DEU CZE SVK HUN SVN ITA CHE LIE', 'ITA': 'FRA CHE AUT SVN SMR VAT',
 'SMR': 'ITA', 'VAT': 'ITA', 'MLT': '', 'SVN': 'ITA AUT HUN HRV', 'HRV': 'SVN HUN SRB BIH MNE', 'BIH': 'HRV SRB MNE',
 'MNE': 'HRV BIH SRB KOS ALB', 'ALB': 'MNE KOS MKD GRC', 'KOS': 'SRB MNE ALB MKD', 'SRB': 'HUN ROU BGR MKD KOS MNE BIH HRV',
 'MKD': 'SRB KOS ALB GRC BGR', 'GRC': 'ALB MKD BGR TUR', 'BGR': 'ROU SRB MKD GRC TUR', 'ROU': 'UKR MDA BGR SRB HUN', 'MDA': 'ROU UKR',
 'HUN': 'AUT SVK UKR ROU SRB HRV SVN', 'SVK': 'CZE POL UKR HUN AUT', 'CZE': 'DEU POL SVK AUT', 'POL': 'DEU CZE SVK UKR BLR LTU RUS',
 'LTU': 'LVA BLR POL RUS', 'LVA': 'EST RUS BLR LTU', 'EST': 'LVA RUS', 'BLR': 'RUS UKR POL LTU LVA', 'UKR': 'RUS BLR POL SVK HUN ROU MDA',
 'RUS': 'NOR FIN EST LVA LTU POL BLR UKR GEO AZE KAZ CHN MNG PRK', 'CYP': 'GBR',
 # Asia
 'TUR': 'GRC BGR GEO ARM AZE IRN IRQ SYR', 'GEO': 'RUS TUR ARM AZE', 'ARM': 'GEO AZE IRN TUR', 'AZE': 'RUS GEO ARM IRN TUR',
 'KAZ': 'RUS CHN KGZ UZB TKM', 'UZB': 'KAZ KGZ TJK AFG TKM', 'TKM': 'KAZ UZB AFG IRN', 'KGZ': 'KAZ CHN TJK UZB', 'TJK': 'KGZ CHN AFG UZB',
 'AFG': 'PAK IRN TKM UZB TJK CHN', 'IRN': 'IRQ TUR ARM AZE TKM AFG PAK', 'IRQ': 'TUR IRN KWT SAU JOR SYR', 'SYR': 'TUR IRQ JOR ISR LBN',
 'LBN': 'SYR ISR', 'ISR': 'LBN SYR JOR EGY PSX', 'PSX': 'ISR JOR EGY', 'JOR': 'SYR IRQ SAU ISR PSX', 'SAU': 'JOR IRQ KWT QAT ARE OMN YEM',
 'KWT': 'IRQ SAU', 'BHR': '', 'QAT': 'SAU', 'ARE': 'SAU OMN', 'OMN': 'ARE SAU YEM', 'YEM': 'SAU OMN', 'PAK': 'IND AFG IRN CHN',
 'IND': 'PAK CHN NPL BTN BGD MMR', 'NPL': 'IND CHN', 'BTN': 'IND CHN', 'BGD': 'IND MMR', 'LKA': '', 'MDV': '',
 'CHN': 'AFG BTN IND KAZ PRK KGZ LAO MNG MMR NPL PAK RUS TJK VNM', 'MNG': 'RUS CHN', 'PRK': 'CHN KOR RUS', 'KOR': 'PRK', 'JPN': '', 'TWN': '',
 'MMR': 'BGD IND CHN LAO THA', 'THA': 'MMR LAO KHM MYS', 'LAO': 'CHN VNM KHM THA MMR', 'KHM': 'THA LAO VNM', 'VNM': 'CHN LAO KHM',
 'MYS': 'THA BRN IDN', 'SGP': '', 'BRN': 'MYS', 'IDN': 'MYS PNG TLS', 'TLS': 'IDN', 'PHL': '',
 # Oceanía
 'AUS': '', 'PNG': 'IDN', 'NZL': '', 'FJI': '', 'SLB': '', 'VUT': '', 'WSM': '', 'TON': '', 'KIR': '', 'TUV': '', 'NRU': '', 'MHL': '', 'FSM': '', 'PLW': '',
 # África
 'EGY': 'LBY SDN ISR PSX', 'LBY': 'TUN DZA NER TCD SDN EGY', 'TUN': 'DZA LBY', 'DZA': 'TUN LBY NER MLI MRT MAR', 'MAR': 'DZA ESP',
 'MRT': 'DZA MLI SEN', 'MLI': 'DZA NER BFA CIV GIN SEN MRT', 'NER': 'DZA LBY TCD NGA BEN BFA MLI', 'TCD': 'LBY SDN CAF CMR NGA NER',
 'SDN': 'EGY LBY TCD CAF SDS ETH ERI', 'SDS': 'SDN ETH KEN UGA COD CAF', 'ERI': 'SDN ETH DJI', 'DJI': 'ERI ETH SOM',
 'ETH': 'ERI DJI SOM KEN SDS SDN', 'SOM': 'DJI ETH KEN', 'KEN': 'ETH SOM TZA UGA SDS', 'UGA': 'SDS KEN TZA RWA COD',
 'RWA': 'UGA TZA BDI COD', 'BDI': 'RWA TZA COD', 'TZA': 'KEN UGA RWA BDI COD ZMB MWI MOZ', 'COD': 'CAF SDS UGA RWA BDI TZA ZMB AGO COG',
 'COG': 'GAB CMR CAF COD AGO', 'CAF': 'TCD SDN SDS COD COG CMR', 'CMR': 'NGA TCD CAF COG GAB GNQ', 'NGA': 'BEN NER TCD CMR',
 'BEN': 'TGO BFA NER NGA', 'TGO': 'GHA BFA BEN', 'GHA': 'CIV BFA TGO', 'CIV': 'LBR GIN MLI BFA GHA', 'LBR': 'SLE GIN CIV',
 'SLE': 'GIN LBR', 'GIN': 'GNB SEN MLI CIV LBR SLE', 'GNB': 'SEN GIN', 'SEN': 'MRT MLI GIN GNB GMB', 'GMB': 'SEN', 'CPV': '',
 'BFA': 'MLI NER BEN TGO GHA CIV', 'GAB': 'GNQ CMR COG', 'GNQ': 'CMR GAB', 'STP': '', 'AGO': 'COG COD ZMB NAM',
 'ZMB': 'COD TZA MWI MOZ ZWE BWA NAM AGO', 'MWI': 'TZA MOZ ZMB', 'MOZ': 'TZA MWI ZMB ZWE ZAF SWZ', 'ZWE': 'ZMB MOZ ZAF BWA',
 'BWA': 'NAM ZMB ZWE ZAF', 'NAM': 'AGO ZMB BWA ZAF', 'ZAF': 'NAM BWA ZWE MOZ SWZ LSO', 'LSO': 'ZAF', 'SWZ': 'ZAF MOZ',
 'MDG': '', 'COM': '', 'MUS': '', 'SYC': '',
}
NB = {k: v.split() for k, v in NB.items()}
if __name__ == '__main__':
    import sys; sys.path.insert(0, '/home/claude/qt/tools'); import countries_all as C
    allc = [i for _, cs in C.REGIONS for i, _, _ in cs]
    print(len(NB), len(allc), set(allc) - set(NB), set(NB) - set(allc))
    for a, l in NB.items():
        for b in l:
            if a not in NB.get(b, []): print('asimétrico', a, b)
    from collections import Counter
    print(sorted(((len(v), k) for k, v in NB.items()), reverse=True)[:10])
    print(Counter(0 if len(v) == 0 else 1 if len(v) <= 3 else 2 if len(v) <= 6 else 3 for v in NB.values()))
