require.config({
  paths: {
    'jquery': 'vendor/jquery',
    'underscore': 'vendor/underscore',
    'backbone': 'vendor/backbone',
    'moment': 'vendor/moment'
  },
  shim: {
    'backbone': {
      deps: ['underscore', 'jquery'],
      exports: 'Backbone'
    }
  }
});

define(['backbone', 'vendor/moment-timezone-with-data'], function(backbone, moment) {
  'use strict';
  return Backbone.Model.extend({
    getFilenameHTMLString: function() {
      return '<a href="#" data-action="show-file">' + _.escape(this.get('filename')) + '</a>';
    },
    getCreatedAtString: function() {
      return moment(this.get('created_time')).local().format('MM/DD/YYYY HH:mm:ss Z');
    },
    getDescription: function() {
      return _.escape(this.get('description'));
    },
    getEntriesCount: function() {
      return this.get('entries');
    },
    getDetails: function() {
      var entries = this.get('entries'), size = this.get('size'), details = [];
      if (!_.isUndefined(entries)) {
        details.push(entries + (entries === 1 ? ' entry' : ' entries'));
      }
      details.push(size < 1024 ? size + ' B' : size < 1048576 ? (size / 1024).toFixed(1) + ' KB' :
                   (size / 1048576).toFixed(1) + ' MB');
      if (this.get('created_time')) {
        details.push('added on ' + this.getCreatedAtString() + (this.get('user') ? ' by ' + this.get('user') : ''));
      }
      return details.join(', ');
    },
    getDeleteIcon: function() {
      return '<span><a href="#" data-content="'+_.escape(encodeURIComponent(this.get('filename')))+
             '" data-action="delete-file"><i class="fa fa-trash fa-lg failed-color"></i></a></span>';
    }
  });
});
