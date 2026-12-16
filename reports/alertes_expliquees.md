# Alertes de fraude expliquées

10 transactions du jeu de test signalées par le modèle sans artefacts : alertes certaines, alertes intermédiaires et fausses alertes.

## Alerte 1 – TRANSFER de 2 115 504 (score 1.00)

Le risque de fraude est maximal (score = 1). La transaction est suspecte car elle débite la totalité du solde de l’émetteur (2 115 504) à 3 h du matin, en transférant la somme à un destinataire dont le solde était nul et qui n’a jamais reçu de fonds auparavant. Il est recommandé de bloquer immédiatement le transfert et de contacter le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 2 – TRANSFER de 5 044 148 (score 1.00)

Le risque de fraude est maximal (score = 1). La transaction est suspecte parce qu’elle porte un montant très élevé, est effectuée à 3 h du matin, et le compte destinataire n’a jamais reçu d’argent auparavant (solde nul). Il est recommandé de bloquer immédiatement la transaction et de contacter le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 3 – TRANSFER de 2 324 907 (score 1.00)

Le risque de fraude est maximal (score = 1). La transaction est suspecte car elle débite la totalité du solde de l’émetteur (2 324 907) en pleine nuit (3 h) vers un compte destinataire qui n’a jamais reçu d’argent et dont le solde reste nul. Il est recommandé de bloquer immédiatement la transaction et de contacter le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 4 – TRANSFER de 2 935 953 (score 1.00)

Le risque de fraude est maximal (score = 1). La transaction est suspecte car elle porte un montant très élevé, intervient à 3 h du matin, et le compte destinataire n’a jamais reçu d’argent auparavant (solde nul). Il est recommandé de bloquer immédiatement le virement et de contacter le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 5 – CASH_OUT de 303 847 (score 0.94)

Le risque de fraude est très élevé (score 0,94). La transaction est suspecte car elle vide complètement le solde de l’émetteur, se fait à 22 h et porte un montant très important. Il est recommandé de bloquer immédiatement l’opération et de contacter le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 6 – CASH_OUT de 217 506 (score 0.93)

Le risque de fraude est très élevé (score 0,93). La transaction est suspecte car elle vide complètement le compte de l’émetteur (solde 0 après) avec un montant très proche du solde disponible et augmente fortement le solde du destinataire, qui n’avait reçu qu’une seule transaction auparavant. Il est recommandé de bloquer la transaction et de contacter immédiatement le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 7 – CASH_OUT de 26 481 (score 0.81)

Le risque de fraude est élevé (score 0,81). La transaction est suspecte car elle vide complètement le compte de l’émetteur (solde passé de 26 481 à 0) avec un montant important, alors que le destinataire possède déjà un solde très élevé. Il est recommandé de bloquer la transaction et de contacter immédiatement le client pour vérification.

*Vérification a posteriori : fraude avérée.*

## Alerte 8 – TRANSFER de 2 718 (score 1.00)

Le risque de fraude est maximal (score = 1,00). La transaction est suspecte car elle vide presque entièrement le compte de l’émetteur (solde passant de 3 016 à 298) et le destinataire n’a aucun solde avant ni après, avec aucune transaction antérieure reçue. Il est recommandé de bloquer immédiatement le transfert et de contacter le client pour vérification.

*Vérification a posteriori : transaction légitime.*

## Alerte 9 – CASH_OUT de 45 459 (score 1.00)

Le risque de fraude est maximal (score = 1,00). La transaction est suspecte parce qu’elle a eu lieu à 2 h du matin, que le solde de l’émetteur était très faible avant le paiement (45 665) et que le montant transféré (45 459) est très proche de ce solde, entraînant un solde résiduel quasi nul. Il est recommandé de bloquer immédiatement l’opération et de la soumettre à une vérification approfondie.

*Vérification a posteriori : transaction légitime.*

## Alerte 10 – CASH_OUT de 766 683 (score 1.00)

Le risque de fraude est maximal (score = 1). La transaction est suspecte parce que le montant très élevé a vidé le solde de l’émetteur (passant de 714 813 à 0) et a fait exploser le solde du destinataire (de 87 471 à 854 154), ce qui correspond aux facteurs clés identifiés. Il est recommandé de bloquer immédiatement la transaction et de contacter le client pour vérification.

*Vérification a posteriori : transaction légitime.*
