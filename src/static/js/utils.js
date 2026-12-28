require.config({
  paths: {
    'spin': 'vendor/spin',
    'noty': 'vendor/jquery.noty',
    'jquery': 'vendor/jquery',
    'underscore': 'vendor/underscore'
  },

  shim: {
    'noty': {
      deps: ['jquery']
    }
  }
});

define(['spin', 'noty', 'underscore'], function(Spinner) {
  'use strict';

  /**
   * Starts a spinner.
   *
   * @param {String} parentDomId The parent element id for spinner.
   * @return {Spinner} object of Spinner
   */
  var startSpinner = function(parentDomId) {
    var opts = {
      lines: 13, // The number of lines to draw
      length: 20, // The length of each line
      width: 10, // The line thickness
      radius: 30, // The radius of the inner circle
      corners: 1, // Corner roundness (0..1)
      rotate: 0, // The rotation offset
      direction: 1, // 1: clockwise, -1: counterclockwise
      color: '#000', // #rgb or #rrggbb or array of colors
      speed: 1, // Rounds per second
      trail: 60, // Afterglow percentage
      shadow: false, // Whether to render a shadow
      hwaccel: false, // Whether to use hardware acceleration
      className: 'spinner', // The CSS class to assign to the spinner
      zIndex: 2e9, // The z-index (defaults to 2000000000)
      top: '150%', // Top position relative to parent
      left: '50%'  // Left position relative to parent
    };
    var spinner = new Spinner(opts).spin();
    $('#' + parentDomId).html(spinner.el);
    return spinner;
  };

  /**
   * Stops a spinner.
   *
   * @param {Spinner} spinner The spinner object to stop.
   */
  var stopSpinner = function(spinner) {
    spinner.stop();
  };

  /**
   * Display an error message.
   *
   * @param {String} msg Error message to display.
   */
  var alertError = function(msg) {
    noty({
      type: 'error',
      text: msg,
      timeout: 2000
    });
  };

  /**
   * Display a success message.
   *
   * @param {String} msg Success message to display.
   */
  var alertSuccess = function(msg) {
    noty({
      type: 'success',
      text: msg,
      timeout: 2000
    });
  };

  /**
   * Get json object of arguments of a task.
   *
   * @param {String} argsString Arguments passed to a task in json string.
   * @return {*} json object
   * @private
   */
  var getTaskArgs = function(argsString) {
    // argsString should be a json string
    if (argsString.trim() === '') {
      return [];
    }

    try {
      return JSON.parse(argsString);
    } catch (e) {
      return JSON.parse('["' + argsString + '"]');
    }
  };

  /**
   * Get the values of the arguments of a job from its form.
   *
   * @param {jQuery} $inputs Input elements made with the template job-class-args.html.
   * @return {Array} values of the arguments
   * @throws {Error} with the message to be displayed if an argument is not valid
   */
  var getFormArgs = function($inputs) {
    var values = _.map($inputs.toArray(), function(input) {
      var type = input.getAttribute('argtype');
      if (type === 'bool') {
        return input.checked;
      }
      if (type === 'range') {
        return parseFloat(input.value);
      }
      if (!$.trim(input.value)) {
        if (input.hasAttribute('argoptional')) {
          return '';
        }
        var descr = input.getAttribute('placeholder');
        throw new Error('Please fill in a ' + descr[0].toLowerCase() + descr.slice(1));
      }
      if (type === 'list') {
        var list;
        try {
          list = getTaskArgs(input.value);
        } catch (e) {}
        if (!_.isArray(list)) {
          throw new Error('Invalid Arguments. Should be valid JSON string, e.g. [1, 2, "test"].');
        }
        return list;
      }
      return input.value;
    });
    // the items of a single list are the arguments themselves
    return $inputs.length === 1 && $inputs[0].getAttribute('argtype') === 'list' ? values[0] : values;
  };

  /**
   * Convert the result of an execution to DOM nodes.
   *
   * @param {String} result HTML report, as a JSON string if the job succeeded or as is if it failed.
   * @return {Array} DOM nodes
   */
  var parseResult = function(result) {
    try {
      result = JSON.parse(result);
    } catch (e) {}
    if (!_.isString(result)) {
      result = _.escape(JSON.stringify(result));
    }
    return $.parseHTML(result.replace(/\t/g, '&nbsp;&nbsp;&nbsp;&nbsp;'));
  };

  /**
   * Get query parameter.
   *
   * @param {String} name query parameter name.
   * @return {String} value of that query parameter.
   */
  var getParameterByName = function(name) {
    var url = window.location.href;
    var results = new RegExp('[\\?&]' + name + '=([^&#]*)').exec(url);
    if (!results) {
      return undefined;
    }
    return results[1] || undefined;
  };

  /**
   * Public functions
   */
  return {
    startSpinner: startSpinner,
    stopSpinner: stopSpinner,

    alertSuccess: alertSuccess,
    alertError: alertError,

    getTaskArgs: getTaskArgs,
    getFormArgs: getFormArgs,
    parseResult: parseResult,
    getParameterByName: getParameterByName
  };
});
