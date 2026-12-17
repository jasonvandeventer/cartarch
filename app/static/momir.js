/* Shared explicit resolution controls; no Oracle interpretation in the browser. */
window.Momir = {
  review(action, message) {
    if (action.type !== 'momir_resolve' || !message.startsWith('Review Oracle text before combat:')) return false;
    const answer = window.prompt(message + '\n\n1: Apply standard keyword combat after reviewing these effects.\n2: Suppress ALL automatic combat damage; resolve effects with the manual controls.\nCancel: leave attack pending.');
    if (answer === '1') action.rules_mode = 'standard';
    else if (answer === '2') action.rules_mode = 'manual';
    else return false;
    return true;
  },
  controls(host, seats, send) {
    if (!host || host.querySelector('.momir-effects')) return;
    const details = document.createElement('details');
    details.className = 'momir-effects';
    details.innerHTML = `<summary>Resolve an effect / create tokens</summary>
      <p>Read Oracle text first. Choose targets and amounts yourself; conditional effects and death triggers are not automatic. Milling to zero does not lose until a draw fails. Tokens leaving the battlefield cease to exist; undo only corrects bookkeeping.</p>
      <label>Player <select name="seat"></select></label>
      <label>Effect <select name="effect"><option value="mill">Mill cards</option><option value="damage">Damage player</option><option value="life">Gain / lose life</option><option value="poison">Poison counters</option><option value="library">Library correction</option><option value="token">Create creature tokens</option></select></label>
      <label>Amount <input name="amount" type="number" value="1" min="-10000" max="10000"></label>
      <fieldset hidden><legend>Token characteristics</legend><label>Name <input name="name" value="Creature token" maxlength="100"></label><label>Power <input name="power" type="number" value="1" min="-100" max="100"></label><label>Toughness <input name="toughness" type="number" value="1" min="1" max="100"></label><label>Keywords (comma separated) <input name="keywords" placeholder="flying, vigilance"></label></fieldset>
      <button type="button">Apply effect</button>`;
    const field = name => details.querySelector(`[name="${name}"]`);
    for (const seat of seats) {
      const option = document.createElement('option'); option.value = seat.id; option.textContent = seat.name;
      field('seat').append(option);
    }
    field('effect').onchange = () => { details.querySelector('fieldset').hidden = field('effect').value !== 'token'; };
    details.querySelector('button').onclick = () => {
      const action = {type:'momir_effect', seat_id:Number(field('seat').value), effect:field('effect').value, amount:Number(field('amount').value)};
      if (action.effect === 'damage') action.type = 'momir_damage';
      if (action.effect === 'token') Object.assign(action, {name:field('name').value, power:Number(field('power').value), toughness:Number(field('toughness').value), keywords:field('keywords').value.split(',').map(k=>k.trim()).filter(Boolean)});
      if (!details.querySelector('input:invalid')) send(action);
    };
    host.append(details);
  }
};
