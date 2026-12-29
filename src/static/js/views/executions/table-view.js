/**
 * executions-table view.
 *
 * @author wenbin@nextdoor.com
 */

require.config({
  paths: {
    'jquery': 'vendor/jquery',
    'underscore': 'vendor/underscore',
    'backbone': 'vendor/backbone',
    'bootstrap': 'vendor/bootstrap',
    'datatables': 'vendor/jquery.dataTables',

    'utils': 'utils',
    'text': 'vendor/text',
    'execution-result': 'templates/execution-result.html'
  },

  shim: {
    'bootstrap': {
      deps: ['jquery']
    },

    'backbone': {
      deps: ['underscore', 'jquery'],
      exports: 'Backbone'
    },

    'datatables': {
      deps: ['jquery'],
      exports: '$.fn.dataTable'
    }
  }
});

define(['utils',
        'text!execution-result',
        'backbone',
        'bootstrap',
        'datatables'], function(utils, ExecutionResultHtml) {
  'use strict';

  return Backbone.View.extend({
    initialize: function() {
      $('body').append(ExecutionResultHtml);

      this.listenTo(this.collection, 'sync', this.render);
      this.listenTo(this.collection, 'request', this.requestRender);
      this.listenTo(this.collection, 'error', this.requestError);

      this.table = $('#executions-table').dataTable({
        // Sorted by last updated time
        'order': [[4, 'desc']],
        // Disable sorting on result column
        "columnDefs": [
          { "orderable": false, "className": "table-result-column", "width": "20px", "targets": 6 }
        ]
      });

      // Delegated event, as only the rows of the current page are in the DOM
      $('#executions-table').on('click', '[data-action=show-result]', _.bind(function(e) {
        e.preventDefault();
        var id = $(e.currentTarget).attr('data-id');
        this.showResult(_.find(this.collection.executions, function(execution) {
          return execution.get('execution_id') === id;
        }));
      }, this));
    },

    /**
     * Show the report of an execution.
     *
     * @param {object} execution
     */
    showResult: function(execution) {
      $('#result-box').html(utils.parseResult(execution.get('result')));
      $('#execution-result-modal').modal();
    },

    /**
     * Request error handler.
     *
     * @param {object} model
     * @param {object} response
     * @param {object} options
     */
    requestError: function(model, response, options) {
      this.spinner.stop();
      utils.alertError('Request failed: ' + response.responseText);
    },

    /**
     * Event handler for starting to send network request.
     */
    requestRender: function() {
      this.table.fnClearTable();
      this.spinner = utils.startSpinner('executions-spinner');
    },

    /**
     * Event handler for finishing fetching execution data.
     */
    render: function() {
      var executions = this.collection.executions;

      var data = [];
      _.each(executions, function(execution) {
        data.push([
          execution.getNameHTMLString(),
          execution.getStatusHTMLString(),
          execution.getRiskHTMLString(),
          execution.getScheduledAtString(),
          execution.getFinishedAtString(),
          execution.getDescription(),
          // The model puts the report in an attribute without escaping "&", so that the browser would decode the
          // escaped HTML characters of the report ; refer to the execution instead
          execution.getResult().replace(/data-content="[^"]*"/, 'data-id="' + execution.get('execution_id') + '"')
        ]);
      });

      if (data.length) {
        this.table.fnClearTable();
        this.table.fnAddData(data);

        // If there's a query parameter result, we'll display the result.
        if (!_.isUndefined(utils.getParameterByName('result'))) {
          this.showResult(executions[0]);
        }
      }

      utils.stopSpinner(this.spinner);
    }
  });
});
