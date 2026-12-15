/* This script only loads on /suggest/. Use real forms for Enter and browser autofill. */
(() => {
  const byId = id => document.getElementById(id);
  const root = byId('frs-suggest');
  const emailForm = byId('email-form');
  const codeForm = byId('code-form');
  const proposalForm = byId('proposal-form');
  const sent = byId('suggest-sent');
  const steps = root.querySelector('.suggest-steps');
  const email = byId('suggest-email');
  const code = byId('suggest-code');
  const type = byId('suggest-type');
  const record = byId('suggest-id');
  const status = byId('suggest-status');
  const retry = byId('suggest-retry');
  const check = byId('suggest-check');
  const params = new URLSearchParams(location.search);
  const id = params.get('term');
  let config, widget, checkScript;
  let token = '';
  let recipient = '';
  let busy = false;

  function message(text = '', error = false) {
    status.textContent = text;
    status.classList.toggle('error', error);
  }

  function controls() {
    for (const button of root.querySelectorAll('button')) button.disabled = busy;
    emailForm.querySelector('button[type=submit]').disabled = busy || !token;
  }

  async function run(work) {
    if (busy) return;
    busy = true;
    controls();
    try {
      await work();
    } catch (error) {
      message(error.message, true);
    } finally {
      busy = false;
      controls();
    }
  }

  async function api(path, data) {
    let response, result;
    try {
      const options = { credentials: 'same-origin', cache: 'no-store' };
      if (data) {
        options.method = 'POST';
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(data);
      }
      response = await fetch('/api/' + path, options);
      result = await response.json();
    } catch {
      throw new Error('Could not reach the suggestion service. Please try again.');
    }
    if (!response.ok) {
      const error = new Error(result.error || 'Could not complete this step. Please try again.');
      error.status = response.status;
      throw error;
    }
    return result;
  }

  function show(panel, focus = true) {
    const panels = [emailForm, codeForm, proposalForm, sent];
    for (const item of panels) item.hidden = item !== panel;
    steps.hidden = panel === sent;
    [...steps.children].forEach((step, i) => {
      if (panel === panels[i]) step.setAttribute('aria-current', 'step');
      else step.removeAttribute('aria-current');
    });
    message();
    retry.hidden = true;
    if (focus) panel.querySelector('h2').focus();
  }

  function removeCheck() {
    if (widget !== undefined) window.turnstile.remove(widget);
    widget = undefined;
    token = '';
    controls();
  }

  function checkFailed() {
    token = '';
    controls();
    message('The verification check could not finish. Please try again.', true);
    retry.hidden = false;
  }

  function loadCheck() {
    if (window.turnstile) return Promise.resolve();
    if (!checkScript) {
      checkScript = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
        script.async = true;
        script.onload = resolve;
        script.onerror = () => {
          script.remove();
          checkScript = undefined;
          reject(new Error('Verification is unavailable.'));
        };
        document.head.appendChild(script);
      });
    }
    return checkScript;
  }

  async function startCheck() {
    removeCheck();
    retry.hidden = true;
    try {
      await loadCheck();
      widget = window.turnstile.render(check, {
        sitekey: config.turnstile_sitekey,
        action: 'taxonomy_email',
        theme: 'light',
        size: check.clientWidth < 310 ? 'compact' : 'flexible',
        callback: value => {
          token = value;
          controls();
          if (!retry.hidden) message();
          retry.hidden = true;
        },
        'expired-callback': () => { token = ''; controls(); },
        'error-callback': () => { checkFailed(); return true; },
        'timeout-callback': checkFailed,
      });
    } catch {
      checkFailed();
    }
  }

  async function showEmail(focus = true) {
    show(emailForm, focus);
    code.value = '';
    byId('use-code').hidden = !recipient;
    if (config.email_mode !== 'open') message('This preview only sends codes to approved email addresses.');
    await startCheck();
  }

  function syncFields() {
    const missing = type.value === 'missing_term';
    byId('missing-fields').hidden = !missing;
    byId('suggest-name').required = missing;
    byId('suggest-text').required = !missing;
    record.required = ['synonym', 'rename', 'move', 'mapping_fix', 'part_vehicle_link', 'missing_term'].includes(type.value);
    byId('id-requirement').textContent = record.required ? '(required)' : '(optional)';
  }

  function resetProposal() {
    proposalForm.reset();
    if (params.get('kind') === 'brand') type.value = 'brand';
    if (/^FRS-[TCVBA]-\d{4,}$/.test(id)) {
      record.value = id;
      const target = byId('suggest-target');
      const name = params.get('name')?.slice(0, 100);
      target.textContent = (name ? name + ' · ' : 'Record ') + id;
      target.hidden = false;
      type.value = { T: 'synonym', C: 'other', V: 'vehicle', B: 'brand', A: 'attribute' }[id[4]];
      if (params.get('kind') === 'missing' && id[4] === 'T') type.value = 'missing_term';
    }
    syncFields();
  }

  function verified(account, focus = true) {
    removeCheck();
    byId('verified-account').textContent = account || '';
    email.value = code.value = recipient = '';
    byId('code-recipient').textContent = '';
    show(proposalForm, focus);
  }

  async function load() {
    byId('suggest-loading').hidden = false;
    message();
    retry.hidden = true;
    try {
      config = await api('config');
      if (!config.email_available) throw new Error('Email suggestions are unavailable right now. Please try again later.');
      const me = await api('me');
      byId('suggest-loading').hidden = true;
      if (me.verified) verified(me.email, false);
      else await showEmail(false);
    } catch (error) {
      retry.hidden = false;
      throw error;
    } finally {
      byId('suggest-loading').hidden = true;
    }
  }

  retry.onclick = () => run(() => emailForm.hidden ? load() : startCheck());
  type.onchange = syncFields;
  function showCode() {
    removeCheck();
    byId('code-recipient').textContent = recipient;
    show(codeForm);
    code.focus();
  }
  byId('use-code').onclick = showCode;
  emailForm.onsubmit = event => {
    event.preventDefault();
    if (!token) return;
    run(async () => {
      const address = email.value.trim();
      message('Sending your code…');
      try {
        await api('verify/start', { email: address, turnstile: token });
      } catch (error) {
        await startCheck();
        throw error;
      }
      recipient = address;
      showCode();
    });
  };
  byId('change-email').onclick = () => run(async () => {
    await showEmail();
    email.focus();
    if (retry.hidden) message('You can request a new code one minute after the last one.');
  });
  codeForm.onsubmit = event => {
    event.preventDefault();
    run(async () => {
      message('Verifying your email…');
      await api('verify/confirm', { email: recipient, code: code.value });
      const me = await api('me');
      if (!me.verified) {
        await showEmail();
        throw new Error('Allow cookies for this site and request another code.');
      }
      verified(me.email);
    });
  };
  const logout = () => run(async () => {
    await api('logout', {});
    resetProposal();
    byId('verified-account').textContent = '';
    byId('code-recipient').textContent = '';
    await showEmail();
  });
  byId('sign-out').onclick = logout;
  byId('finish').onclick = logout;
  byId('another-suggestion').onclick = () => {
    resetProposal();
    show(proposalForm);
  };
  proposalForm.onsubmit = event => {
    event.preventDefault();
    run(async () => {
      message('Sending your suggestion…');
      const body = Object.fromEntries(new FormData(proposalForm));
      let result;
      try {
        result = await api('proposals', body);
      } catch (error) {
        if (error.status === 401) {
          await showEmail();
          throw new Error('Verify your email again to finish. Your draft is still here.');
        }
        throw error;
      }
      if (!result.reference) throw new Error('We could not confirm receipt. Please try again.');
      const issue = byId('suggest-issue');
      issue.hidden = !result.issue_url;
      if (result.issue_url) issue.href = result.issue_url;
      byId('suggest-reference').textContent = 'Reference ' + result.reference;
      proposalForm.reset();
      show(sent);
    });
  };
  resetProposal();
  run(load);
})();
